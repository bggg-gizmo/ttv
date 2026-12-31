import unittest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication,QWidget,QVBoxLayout,QLabel,QSplitter,QScrollArea
from PySide6.QtTest import QTest
from ttv.ui.sidebar_sections import SectionDeck


class SidebarSectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([])

    def test_sections_have_no_resizers_or_nested_scrollers_and_remember_collapse(self):
        class Owner:
            def __init__(self):self.config={}
            def persist_sidebar_section(self,key,value):self.config.setdefault('sidebar_sections',{})[key]=value
        owner=Owner();window=QWidget();self.addCleanup(window.close);layout=QVBoxLayout(window)
        deck=SectionDeck(owner,'Image Studio');layout.addWidget(deck)
        for name in ('Model and extensions','Generation','Output'):
            section=deck.add_section(name)
            for index in range(3):section.addWidget(QLabel('Control '+str(index)))
        window.resize(300,700);window.show();self.app.processEvents()
        self.assertEqual(deck.findChildren(QSplitter),[]);self.assertEqual(deck.findChildren(QScrollArea),[])
        toggle=deck.sections['Generation'][1];QTest.mouseClick(toggle,Qt.MouseButton.LeftButton)
        self.app.processEvents();self.assertFalse(toggle.isChecked())
        self.assertTrue(deck.sections['Generation'][2].isHidden())
        other=SectionDeck(owner,'Image Studio');self.addCleanup(other.close);other.add_section('Generation')
        self.assertFalse(other.sections['Generation'][1].isChecked())
        edit=SectionDeck(owner,'Image to Image');self.addCleanup(edit.close);edit.add_section('Generation')
        self.assertTrue(edit.sections['Generation'][1].isChecked())
