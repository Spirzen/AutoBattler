import random
import settings


class MapNode:
    """Single node on the path map."""

    def __init__(self, node_type: str, floor: int, col: int, row: int):
        self.type = node_type
        self.floor = floor
        self.col = col
        self.row = row
        self.connections: list[MapNode] = []
        self.visited = False
        self.available = False
        self.completed = False

    @property
    def color(self):
        return settings.NODE_COLORS.get(self.type, (100, 100, 100))

    @property
    def label(self):
        import locale as loc
        return loc.NODE_LABELS.get(self.type, "?")


class GameMap:
    """Procedurally generated path map."""

    FLOORS = 15
    COLS = 7
    ROWS_PER_FLOOR = 3

    def __init__(self, act: int = 1):
        self.act = act
        self.floors: list[list[MapNode]] = []
        self.current_node: MapNode | None = None
        self.boss_node: MapNode | None = None
        self._generate()

    def _generate(self):
        self.floors = []
        for f in range(self.FLOORS):
            floor_nodes = []
            num_nodes = random.randint(2, 4) if f > 0 and f < self.FLOORS - 1 else 1
            rows = random.sample(range(self.ROWS_PER_FLOOR), min(num_nodes, self.ROWS_PER_FLOOR))
            rows.sort()

            for i, row in enumerate(rows):
                if f == 0:
                    ntype = settings.NODE_COMBAT
                elif f == self.FLOORS - 1:
                    ntype = settings.NODE_BOSS
                elif f % 5 == 0 and i == 0:
                    ntype = settings.NODE_REST
                else:
                    ntype = self._random_node_type(f)

                node = MapNode(ntype, f, i, row)
                floor_nodes.append(node)

            self.floors.append(floor_nodes)

        self._connect_floors()
        if self.floors:
            for node in self.floors[0]:
                node.available = True
        if self.floors:
            self.boss_node = self.floors[-1][0]

    def _random_node_type(self, floor: int) -> str:
        weights = {
            settings.NODE_COMBAT: 45,
            settings.NODE_ELITE: 12,
            settings.NODE_REST: 8,
            settings.NODE_SHOP: 10,
            settings.NODE_TREASURE: 8,
            settings.NODE_EVENT: 17,
        }
        if floor < 3:
            weights[settings.NODE_ELITE] = 0
        types = list(weights.keys())
        w = [weights[t] for t in types]
        return random.choices(types, weights=w)[0]

    def _connect_floors(self):
        for f in range(len(self.floors) - 1):
            current = self.floors[f]
            next_floor = self.floors[f + 1]
            for node in current:
                nearby = sorted(next_floor, key=lambda n: abs(n.row - node.row))
                connections = nearby[:random.randint(1, min(2, len(nearby)))]
                for target in connections:
                    if target not in node.connections:
                        node.connections.append(target)

            for target in next_floor:
                if not any(target in n.connections for n in current):
                    closest = min(current, key=lambda n: abs(n.row - target.row))
                    closest.connections.append(target)

    def select_node(self, node: MapNode) -> bool:
        if not node.available or node.visited:
            return False
        if self.current_node:
            if node not in self.current_node.connections:
                return False
        self.current_node = node
        node.visited = True
        node.completed = False
        for n in self.get_all_nodes():
            n.available = False
        for conn in node.connections:
            conn.available = True
        return True

    def complete_current_node(self):
        if self.current_node:
            self.current_node.completed = True

    def get_all_nodes(self) -> list[MapNode]:
        nodes = []
        for floor in self.floors:
            nodes.extend(floor)
        return nodes

    def get_available_nodes(self) -> list[MapNode]:
        return [n for n in self.get_all_nodes() if n.available and not n.visited]

    def is_boss_floor(self) -> bool:
        return self.current_node and self.current_node.type == settings.NODE_BOSS

    def get_floor_progress(self) -> tuple[int, int]:
        if not self.current_node:
            return 0, self.FLOORS
        return self.current_node.floor + 1, self.FLOORS
