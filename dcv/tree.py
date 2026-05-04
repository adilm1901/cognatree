class Node:
    def __init__(self, value: str, parent=None):
        self.value = value          # the word / ancestor
        self.parent = parent        # parent Node or None
        self.children = []          # list[Node]

    def add_child(self, child: "Node"):
        child.parent = self
        self.children.append(child)

    def path_to_root(self):
        """
        Return list of values from this node up to the root.
        E.g. ['Old English', 'Proto-Germanic', 'Proto-Indo-European']
        """
        node = self
        path = []
        while node is not None:
            path.append(node.value)
            node = node.parent
        return path

    def __repr__(self):
        return f"Node({self.value!r})"
    
def build_linear_tree(lineage: list[str]) -> Node:
    """
    Quick helper for now:
    given ['Proto-Indo-European', 'Proto-Germanic', 'Old English', 'English'],
    build a chain of nodes and return the LAST node ('English').
    """
    if not lineage:
        raise ValueError("lineage must not be empty")

    root = Node(lineage[0])
    current = root
    for value in lineage[1:]:
        child = Node(value)
        current.add_child(child)
        current = child

    return current  # leaf node
