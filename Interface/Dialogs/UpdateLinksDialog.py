import math
import queue
import threading

from PyQt6 import QtCore
from PyQt6.QtWidgets import QDialog, QLabel, QGridLayout, QProgressBar


class UpdateLinksDialog(QDialog):
    def __init__(self, ReplaceQueue, Page, MainWindow):
        super().__init__(parent=MainWindow)

        # Store Parameters
        self.ReplaceQueue = ReplaceQueue
        self.Page = Page
        self.MainWindow = MainWindow

        # Variables
        self.OkayToClose = False

        # Label
        self.Label = QLabel(f"Updating links...")

        # Progress Bar
        self.ProgressBar = QProgressBar()

        # Layout
        self.Layout = QGridLayout()
        self.Layout.addWidget(self.Label, 0, 0)
        self.Layout.addWidget(self.ProgressBar, 0, 1)
        self.setLayout(self.Layout)

        # Set Window Title and Icon
        self.setWindowTitle("Updating Links")
        self.setWindowIcon(self.MainWindow.WindowIcon)

        # Queue
        FirstPassQueue = queue.Queue()
        SecondPassQueue = queue.Queue()
        for Replacement in self.ReplaceQueue:
            FirstPassQueue.put(Replacement)
            SecondPassQueue.put(Replacement)

        # Update Links Thread
        UpdateLinksThreadInst = UpdateLinksThread(FirstPassQueue, SecondPassQueue, self.Page, self.MainWindow)
        UpdateLinksThreadInst.start()

        # Set Up Status Checking
        StatusThreadInst = StatusThread(UpdateLinksThreadInst)
        StatusThreadInst.UpdateProgressSignal.connect(lambda: self.UpdateProgress(UpdateLinksThreadInst))
        StatusThreadInst.UpdateCompleteSignal.connect(self.UpdateComplete)
        StatusThreadInst.start()

        # Execute Dialog
        self.exec()

    def UpdateProgress(self, UpdateLinksThread):
        UpdateLinksProgress = math.floor((UpdateLinksThread.UpdatesMade / UpdateLinksThread.UpdatesNeeded) * 100)
        self.ProgressBar.setValue(UpdateLinksProgress)

    def UpdateComplete(self):
        self.OkayToClose = True
        self.close()

    def closeEvent(self, event):
        if self.OkayToClose:
            return super().closeEvent(event)
        else:
            event.ignore()


class UpdateLinksThread(threading.Thread):
    def __init__(self, FirstPassQueue, SecondPassQueue, Page, MainWindow):
        # Store Parameters
        self.FirstPassQueue = FirstPassQueue
        self.SecondPassQueue = SecondPassQueue
        self.Page = Page
        self.MainWindow = MainWindow

        # Variables
        self.UpdateComplete = False
        self.UpdatesMade = 0
        self.UpdatesNeeded = self.FirstPassQueue.qsize() + self.SecondPassQueue.qsize()

        super().__init__(name="UpdateLinksThread", daemon=True)

    def run(self):
        while not self.FirstPassQueue.empty():
            QueuedReplacement = self.FirstPassQueue.get()
            if self.Page is None:
                self.MainWindow.SearchWidgetInst.ReplaceAllInNotebook(SearchText=QueuedReplacement[0], ReplaceText=QueuedReplacement[1], MatchCase=True, DelayTextUpdate=True)
            else:
                self.MainWindow.SearchWidgetInst.ReplaceAllInPageAndSubPages(self.Page, SearchText=QueuedReplacement[0], ReplaceText=QueuedReplacement[1], MatchCase=True)
            self.UpdatesMade += 1

        while not self.SecondPassQueue.empty():
            QueuedReplacement = self.SecondPassQueue.get()
            if self.Page is None:
                self.MainWindow.SearchWidgetInst.ReplaceAllInNotebook(SearchText=QueuedReplacement[1], ReplaceText=QueuedReplacement[2], MatchCase=True, DelayTextUpdate=True)
            else:
                self.MainWindow.SearchWidgetInst.ReplaceAllInPageAndSubPages(self.Page, SearchText=QueuedReplacement[1], ReplaceText=QueuedReplacement[2], MatchCase=True)
            self.UpdatesMade += 1

        self.UpdateComplete = True


class StatusThread(QtCore.QObject):
    UpdateProgressSignal = QtCore.pyqtSignal()
    UpdateCompleteSignal = QtCore.pyqtSignal()

    def __init__(self, UpdateLinksThread):
        super().__init__()
        self.UpdateLinksThread = UpdateLinksThread
        self.Thread = threading.Thread(target=self.run, daemon=True)

    def start(self):
        self.Thread.start()

    def run(self):
        while not self.UpdateLinksThread.UpdateComplete:
            self.UpdateProgressSignal.emit()
        self.UpdateCompleteSignal.emit()
