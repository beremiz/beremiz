"""Regression tests for Windows drive entries in the project file browser."""

import ntpath
import unittest
from types import MethodType, SimpleNamespace
from unittest.mock import Mock, patch

from controls import FolderTree as folder_tree


class TestFolderTree(unittest.TestCase):
    def setUp(self):
        # Use the real FolderTree methods without creating native widgets.
        self.panel = SimpleNamespace(
            CurrentFilter="",
            Tree=Mock(),
            TreeImageDict={folder_tree.DRIVE: 0},
        )
        self.panel._GetFolderChildren = MethodType(
            folder_tree.FolderTree._GetFolderChildren, self.panel
        )
        self.panel.GenerateTreeBranch = MethodType(
            folder_tree.FolderTree.GenerateTreeBranch, self.panel
        )

        files = {"b:\\": ["file.csv"], "c:\\": []}

        def listdir(path):
            if path == "d:\\":
                raise OSError("drive unavailable")
            return files[path]

        path = Mock(wraps=ntpath)
        path.exists.side_effect = lambda name: name in (*files, "d:\\")
        path.isdir.return_value = False

        platform = patch.object(folder_tree.wx, "Platform", "__WXMSW__")
        filesystem = patch.object(
            folder_tree, "os", SimpleNamespace(path=path, listdir=listdir)
        )
        platform.start()
        self.addCleanup(platform.stop)
        filesystem.start()
        self.addCleanup(filesystem.stop)

    def test_drive_children_are_counts(self):
        self.assertEqual(
            self.panel._GetFolderChildren("/"),
            [("b:\\", folder_tree.DRIVE, 1),
             ("c:\\", folder_tree.DRIVE, 0),
             ("d:\\", folder_tree.DRIVE, 0)],
        )

    def test_generate_drive_branch(self):
        tree = self.panel.Tree
        root = Mock()
        invalid_item = Mock()
        invalid_item.IsOk.return_value = False
        tree.GetFirstChild.return_value = (invalid_item, None)
        tree.GetNextChild.return_value = (invalid_item, None)
        items = [Mock(), Mock(), Mock()]
        tree.AppendItem.side_effect = items
        tree.IsExpanded.return_value = False

        self.panel.GenerateTreeBranch(root, "/")

        tree.SetItemHasChildren.assert_called_once_with(items[0])
