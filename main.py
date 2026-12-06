import sys

from PySide6.QtWidgets import QApplication

from app.controllers.main_controller import MainController
from app.views.main_window import MainWindow


def main() -> int:
    if sys.platform == "win32":  # faz a barra de tarefas usar o ícone do app, não o do python.exe
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("nfxremessa.app")
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # base neutra para o QSS ficar igual em qualquer Windows
    view = MainWindow()
    controller = MainController(view)  # noqa: F841 - mantém referência viva
    view.show()
    controller.restore_session()  # recarrega os últimos arquivos usados
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
