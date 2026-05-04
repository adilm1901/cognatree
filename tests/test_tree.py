from dcv.tree import Node, build_linear_tree


def test_add_child_and_parent_link():
    root = Node("Proto-Germanic")
    child = Node("Old English")

    root.add_child(child)

    assert root.children[0] is child
    assert child.parent is root


def test_build_linear_tree_and_path_to_root():
    leaf = build_linear_tree(
        ["Proto-Indo-European", "Proto-Germanic", "Old English", "English"]
    )

    path = leaf.path_to_root()

    # path is from leaf up to root
    assert path == ["English", "Old English", "Proto-Germanic", "Proto-Indo-European"]
