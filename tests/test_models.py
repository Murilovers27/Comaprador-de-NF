import sys
from datetime import datetime
from pathlib import Path

import openpyxl
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.models.comparison import compare  # noqa: E402
from app.models.errors import ReportError  # noqa: E402
from app.models.exporter import export_xlsx  # noqa: E402
from app.models.nf import nf_from_filename, strip_zeros  # noqa: E402
from app.models.sap_report import read_sap  # noqa: E402
from app.models.sharepoint_list import read_txt_nfs  # noqa: E402

HEADER = ["Número da OV", "Item/Posição", "Data do Documento", "Número NF", "Criado por", "Número Remessa"]


def make_sap(path, rows, header=HEADER):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(header)
    for r in rows:
        ws.append(r)
    wb.save(path)


def test_strip_zeros():
    assert strip_zeros("000051411") == "51411"
    assert strip_zeros("") == ""
    assert strip_zeros(None) == ""
    assert strip_zeros("0000") == ""


@pytest.mark.parametrize("line,expected", [
    ("51441.pdf", "51441"),
    ("51441-1.pdf", "51441"),
    ("51441_2.PDF", "51441"),
    ("000051441.pdf", "51441"),
    ("C:\\pasta\\51441.pdf", "51441"),
    ('"sub/51441.pdf"', "51441"),
    ("sem numero.pdf", ""),
])
def test_nf_from_filename(line, expected):
    assert nf_from_filename(line) == expected


def test_read_txt(tmp_path):
    p = tmp_path / "l.txt"
    p.write_text("51411.pdf\n51412-1.pdf\n\nlixo.pdf\n51411.pdf\n", encoding="utf-8-sig")
    assert read_txt_nfs(str(p)) == {"51411", "51412"}


def test_read_sap_missing_column(tmp_path):
    p = tmp_path / "s.xlsx"
    make_sap(p, [], header=["Número NF", "Número Remessa"])
    with pytest.raises(ReportError, match="Data do Documento"):
        read_sap(str(p))


def test_compare_and_export(tmp_path):
    d5, d6 = datetime(2026, 5, 5), datetime(2026, 6, 2)
    p = tmp_path / "s.xlsx"
    make_sap(p, [
        ["1", "10", d5, "000051411", "u", "0081471459"],
        ["1", "20", d5, "000051411", "u", "0081471459"],  # item repetido
        ["2", "10", d5, "000051412", "u", "0081471460"],  # não está no SharePoint
        ["3", "10", d5, "000051413", "u", ""],  # sem remessa
        ["4", "10", d5, "", "u", ""],  # sem NF
        ["5", "10", d6, "000051414", "u", "0081471461"],  # outro mês
    ])
    rep = read_sap(str(p))
    assert rep.months() == [(2026, 5), (2026, 6)]
    res = compare(rep, {"51411", "51413", "51414"}, 2026, 5)
    assert res.matched == [("51411", "81471459")]
    assert res.no_remessa == ["51413"]
    assert res.nfs_mes == 3 and res.not_found == 1

    out = tmp_path / "o.xlsx"
    export_xlsx(str(out), res.matched)
    ws = openpyxl.load_workbook(out).active
    assert [c.value for c in ws[1]] == ["NF", "Remessa"]
    assert [c.value for c in ws[2]] == [51411, 81471459]


def make_base(path, rows, sheet2=None):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["titulo qualquer"])  # linha antes do cabeçalho
    ws.append(["NF", "Remessa", "Data"])
    for r in rows:
        ws.append(r)
    if sheet2:
        w2 = wb.create_sheet("Abril")
        w2.append(["NF", "Remessa", "Data"])
        for r in sheet2:
            w2.append(r)
    wb.save(path)


def test_read_base_formats_and_sheets(tmp_path):
    from app.models.base_sheet import read_base

    p = tmp_path / "b.xlsx"
    make_base(p, [[51411, 81471459, "01/05"], ["000051412", "0081471460", None], ["51413-1", None, None]],
              sheet2=[[24871, 5, None]])
    b = read_base(str(p))
    assert b == {"51411": {"81471459"}, "51412": {"81471460"}, "51413": set(), "24871": {"5"}}


def test_read_base_without_nf_header(tmp_path):
    from app.models.base_sheet import read_base

    p = tmp_path / "b.xlsx"
    wb = openpyxl.Workbook()
    wb.active.append(["coisa", "outra"])
    wb.save(p)
    with pytest.raises(ReportError, match="NF"):
        read_base(str(p))


def test_compare_skips_base(tmp_path):
    d5 = datetime(2026, 5, 5)
    p = tmp_path / "s.xlsx"
    make_sap(p, [
        ["1", "10", d5, "000051411", "u", "0081471459"],  # já na base, mesma remessa
        ["2", "10", d5, "000051412", "u", "0081471460"],  # já na base, remessa diferente
        ["3", "10", d5, "000051413", "u", "0081471461"],  # nova
        ["4", "10", d5, "000051414", "u", ""],  # já na base, sem remessa no SAP
    ])
    rep = read_sap(str(p))
    base = {"51411": {"81471459"}, "51412": {"999"}, "51414": set()}
    res = compare(rep, {"51411", "51412", "51413", "51414"}, 2026, 5, base)
    assert res.matched == [("51413", "81471461")]
    assert res.already_in_base == ["51411", "51412", "51414"]
    assert res.base_mismatch == ["51412"]
    assert res.not_found == 0 and res.no_remessa == []
    # sem base, tudo como antes
    assert len(compare(rep, {"51411", "51413"}, 2026, 5).matched) == 2


def test_year_progress_and_missing(tmp_path):
    from app.models.dashboard import COMPLETO, PARCIAL, PENDENTE, SEM_NFS, missing_months, year_progress

    p = tmp_path / "s.xlsx"
    make_sap(p, [
        ["1", "10", datetime(2026, 1, 5), "000000001", "u", "0000000011"],  # jan: lançada
        ["2", "10", datetime(2026, 2, 5), "000000002", "u", "0000000022"],  # fev: lançada
        ["3", "10", datetime(2026, 2, 6), "000000003", "u", "0000000033"],  # fev: pendente -> parcial
        ["4", "10", datetime(2026, 3, 5), "000000004", "u", "0000000044"],  # mar: pendente
        ["5", "10", datetime(2026, 4, 5), "000000005", "u", "0000000055"],  # abr: fora do SharePoint
    ])
    rep = read_sap(str(p))
    prog = year_progress(rep, {"1", "2", "3", "4"}, {"1": {"11"}, "2": {"22"}}, 2026)
    assert len(prog) == 12
    assert [prog[i].status for i in range(5)] == [COMPLETO, PARCIAL, PENDENTE, SEM_NFS, SEM_NFS]
    assert (prog[1].done, prog[1].pending, prog[1].total) == (1, 1, 2)
    assert missing_months(prog) == 11


def test_audit_txt_in_base(tmp_path):
    from app.models.audit import FORA_DO_SAP, PODE_LANCAR, SEM_REMESSA, audit_txt_in_base

    p = tmp_path / "s.xlsx"
    make_sap(p, [
        ["1", "10", datetime(2026, 5, 5), "000000001", "u", "0000000011"],
        ["2", "10", datetime(2026, 5, 5), "000000002", "u", "0000000022"],
        ["3", "10", datetime(2026, 5, 5), "000000003", "u", ""],
    ])
    rep = read_sap(str(p))
    res = audit_txt_in_base({"1", "2", "3", "99"}, {"1": {"11"}}, rep)
    assert (res.total, res.ok) == (4, 1)
    assert [(r.nf, r.situacao) for r in res.faltantes] == [("2", PODE_LANCAR), ("3", SEM_REMESSA), ("99", FORA_DO_SAP)]
    assert res.faltantes[0].remessa == "22" and res.faltantes[0].mes == "05/2026"


def test_read_folder_nfs(tmp_path):
    from app.models.sharepoint_list import read_folder_nfs

    (tmp_path / "2026" / "maio").mkdir(parents=True)
    for rel in ["51411.pdf", "51412-1.PDF", "2026/51413.pdf", "2026/maio/51414.jpg",
                "relatorio_2026.xlsx", "~$51415.pdf", "leia-me.txt", "sem numero.pdf"]:
        (tmp_path / rel).write_bytes(b"x")
    assert read_folder_nfs(str(tmp_path)) == {"51411", "51412", "51413", "51414"}
    assert read_folder_nfs(str(tmp_path), recursive=False) == {"51411", "51412"}
    with pytest.raises(ReportError, match="pasta"):
        read_folder_nfs(str(tmp_path / "nao_existe"))


def test_audit_base_in_txt(tmp_path):
    from app.models.audit import SEM_ARQUIVO, SEM_ARQUIVO_FORA_SAP, audit_base_in_txt

    p = tmp_path / "s.xlsx"
    make_sap(p, [
        ["1", "10", datetime(2026, 5, 5), "000000001", "u", "0000000011"],
        ["2", "10", datetime(2026, 5, 5), "000000002", "u", "0000000022"],
    ])
    rep = read_sap(str(p))
    base = {"1": {"11"}, "2": {"22"}, "777": {"5", "6"}}
    res = audit_base_in_txt({"1"}, base, rep)  # SharePoint só tem a NF 1
    assert (res.total, res.ok) == (3, 1)
    assert [(r.nf, r.situacao) for r in res.faltantes] == [("2", SEM_ARQUIVO), ("777", SEM_ARQUIVO_FORA_SAP)]
    assert res.faltantes[0].mes == "05/2026" and res.faltantes[1].remessa == "5, 6"
