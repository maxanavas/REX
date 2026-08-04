# =============================================================================
# ADS RESULTS EXTRACTOR MENU INTEGRATION
# =============================================================================
#
# Author:
#     Max Anacleto Vasconcelos
#
# Purpose:
#     Integrate the Results Extractor (REX.py) utility into the
#     Keysight ADS graphical user interface through a custom menu.
#
# Description:
#     This ADS Addon:
#
#     1. Creates a custom menu hierarchy within ADS:
#
#            Custom Applications
#                └── Results Extractor
#                        └── Execute
#
#     2. Allows the user to select:
#
#            - Input directory containing ADS datasets (*.ds)
#            - Output CSV report location
#
#     3. Launches the Results Extractor utility (REX.py) as an
#        independent background process.
#
#     4. Passes the selected input and output paths through
#        command-line arguments.
#
#     5. Enables extraction of NF and Gain summary reports directly
#        from the ADS GUI without requiring terminal interaction.
#
# Menu Location:
#
#     Custom Applications
#         └── Results Extractor
#                 └── Execute
#
# User Workflow:
#
#     Execute
#         ↓
#     Select Dataset Directory
#         ↓
#     Select Output CSV File
#         ↓
#     Launch REX.py
#         ↓
#     Generate Results Report
#
# External Script:
#
#     /home/anaclem/REX.py
#
# Python Interpreter:
#
#     /rds/prod/tools/ads/default_iode/linux/tools/python/bin/python3
#
# Dependencies:
#
#     - Keysight ADS Python API
#     - PySide6
#     - Python subprocess module
#
# Notes:
#
#     - Menu is created only for the ADS Main Window.
#     - Execution is performed in a separate process.
#     - ADS remains responsive while the report is generated.
#     - User cancellation of any file dialog aborts execution.
#
# Revision History:
#
#     2026-08-03
#         Initial release.
#         Added ADS menu integration.
#         Added input directory selection dialog.
#         Added output CSV file selection dialog.
#         Added external execution of REX.py.
#
# =============================================================================
import keysight.ads.de.app as app
import subprocess

from PySide6.QtWidgets import QFileDialog


def generate_menu(addon: "Addon", win_def: "WindowDefinition") -> None:

    win_type = win_def.window_type

    # Add menu only to the ADS main window
    if win_type == app.WindowType.MAIN_WINDOW:

        # Create submenu
        rex_menu = app.Menu("Results Extractor")

        # Find or create top-level menu
        menu_bar = win_def.menubar
        my_menu = menu_bar.find_menu("Custom Applications")

        if my_menu is None:
            my_menu = app.Menu("Custom Applications")
            menu_bar.add_menu(my_menu)

        # Add submenu
        my_menu.add_menu(rex_menu)

        # Add action
        rex_menu.add_action(
            app.Action("Execute", my_handler, None)
        )


def my_handler(action, window):

    from PySide6.QtWidgets import QFileDialog
    import subprocess

    input_dir = QFileDialog.getExistingDirectory(
        None,
        "Select Input Directory"
    )

    if not input_dir:
        return

    output_file, _ = QFileDialog.getSaveFileName(
        None,
        "Select Output File",
        "results.csv",
        "CSV Files (*.csv);;All Files (*)",
        options=QFileDialog.Option.DontUseNativeDialog
    )

    if not output_file:
        return

    subprocess.Popen(
        [
            "/rds/prod/tools/ads/default_iode/linux/tools/python/bin/python3",
            "/home/anaclem/REx/REX.py",
            "--input",
            input_dir,
            "--output",
            output_file,
        ],
        close_fds=True,
        start_new_session=True,
    )