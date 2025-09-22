import random
import time
import os
import sys
from collections import deque
from numpy import insert
from zmq import NULL

class Data:
    def __init__(self, wall,door,dir,start,end):
        self.wall = wall
        self.door = door
        self.dir = dir 
        self.start = start #coin sup gauche
        self.end = end #coin inf droit

class TreeNode:
    def __init__(self, Data):
        self.data = Data
        self.left = None
        self.right = None
        self.marked = False #vista: marque = 0,1 ou 2 avec 2 = exit
        self.parent = None
        self.piece_id = None
        self.door_id = None
        self.is_exit = False




doors_pieces = []  # Liste des correspondances porte <-> pièces
piece_counter = [0]  # Pour générer des identifiants uniques de pièce
door_counter = [0]

width = int(sys.argv[1]) if len(sys.argv) > 1 else 10
height = int(sys.argv[2]) if len(sys.argv) > 2 else width
seed = int(sys.argv[3]) if len(sys.argv) > 3 else random.randint(0, 0xFFFF_FFFF)

random.seed(seed)

grid = [[0] * width for _ in range(height)]
root_data = Data(None,None,None,(0,0),(width-1,height-1))
root = TreeNode(root_data)
exit_n = NULL
S, E = 1, 2
HORIZONTAL, VERTICAL = 1, 2





def display_maze(grid):
    os.system('cls' if os.name == 'nt' else 'clear')
    # Affichage des index de colonnes
    print("  ", end="")
    for x in range(len(grid[0])):
        print(f"{x:2}", end="")
    print()
    print("   " + "_" * (len(grid[0]) * 2 - 1))
    for y, row in enumerate(grid):
        # Affichage de l'index de ligne
        print(f"{y:2}", end="")
        # Afficher '|' sauf pour la toute premiere case (coin haut gauche)

        print("|", end="")
        for x, cell in enumerate(row):
            bottom = y + 1 >= len(grid)
            south = (cell & S != 0 or bottom)
            south2 = (x + 1 < len(row) and grid[y][x + 1] & S != 0 or bottom)
            east = (cell & E != 0 or x + 1 >= len(row))
            print("_" if south else " ", end="")
            print("|" if east else ("_" if south and south2 else " "), end="")
        print()

def choose_orientation(width, height):
    if width < height:
        return HORIZONTAL
    elif height < width:
        return VERTICAL
    else:
        return HORIZONTAL if random.randint(0, 1) == 0 else VERTICAL

def update_doors_pieces(old_piece_id, new_nodes):
    """Met à jour les références aux nœuds dans doors_pieces"""
    for i, (node_left, node_right) in enumerate(doors_pieces):
        # Si l'ancienne pièce est référencée, la remplacer par le nouveau nœud
        if node_left and node_left.piece_id == old_piece_id:
            doors_pieces[i] = (new_nodes[0], node_right)
        if node_right and node_right.piece_id == old_piece_id:
            doors_pieces[i] = (node_left, new_nodes[1])

#O(nlogn) (if dont create grid)
def divide(grid, x, y, width, height, orientation, parent=None, piece_id=None):
    if piece_id is None:
        piece_id = piece_counter[0]
        piece_counter[0] += 1

    if width < 2 or height < 2:
        # Feuille : pièce finale
        node = TreeNode(Data(None, None, None, (x, y), (x + width - 1, y + height - 1)))
        node.parent = parent
        node.piece_id = piece_id
        return node

    horizontal = (orientation == HORIZONTAL)
    wx = x + (0 if horizontal else random.randint(0, width - 2))
    wy = y + (random.randint(0, height - 2) if horizontal else 0)
    px = wx + (random.randint(0, width - 1) if horizontal else 0)
    py = wy + (0 if horizontal else random.randint(0, height - 1))
    dx = 1 if horizontal else 0
    dy = 0 if horizontal else 1
    length = width if horizontal else height
    dir = S if horizontal else E

    # Numéro de porte
    door_id = door_counter[0]
    door_counter[0] += 1

    # Crée le nœud courant
    node_data = Data((wx, wy), (px, py), HORIZONTAL if horizontal else VERTICAL, (x, y), (x + width - 1, y + height - 1))
    node = TreeNode(node_data)
    node.parent = parent
    node.door_id = door_id
    node.piece_id = piece_id

    # Dessiner la porte dans la grille
    for i in range(length):
        if wx != px or wy != py:
            grid[wy][wx] |= dir
        wx += dx
        wy += dy

    # Diviser récursivement les sous-arbres
    if horizontal:
        left_node = divide(grid, x, y, width, wy - y + 1, choose_orientation(width, wy - y + 1), node)
        right_node = divide(grid, x, wy + 1, width, y + height - wy - 1, choose_orientation(width, y + height - wy - 1), node)
    else:
        left_node = divide(grid, x, y, wx - x + 1, height, choose_orientation(wx - x + 1, height), node)
        right_node = divide(grid, wx + 1, y, x + width - wx - 1, height, choose_orientation(x + width - wx - 1, height), node)

    # Assigner les enfants au nœud courant
    node.left = left_node
    node.right = right_node

    # Stocker les références aux nœuds enfants dans doors_pieces
    doors_pieces.append((left_node, right_node))
    
    # Mettre à jour les références dans les portes existantes
    update_doors_pieces(piece_id, (left_node, right_node))

    return node



def print_tree(node, level=0):
    if node is None:
        return
    indent = "  " * level
    if node.is_exit:
        print(f"{indent}EXIT at {node.data.start}")
    elif node.data.wall:
        print(f"{indent}Wall: {node.data.wall}, Door: {node.data.door}, Dir: {'H' if node.data.dir == HORIZONTAL else 'V'}, Room: {node.data.start} to {node.data.end}")
    elif node.left is None and node.right is None:
        print(f"{indent}Room: {node.data.start} to {node.data.end}")
    print_tree(node.left, level + 1)
    print_tree(node.right, level + 1)


def lca_node_only(n1, n2):
    if n1 is None or n2 is None:
        return None
    
    # Marquer tous les ancêtres de n1
    current = n1
    while current is not None:
        current.marked = True
        current = current.parent
    
    # Trouver le LCA en remontant depuis n2
    lca_node = n2
    while lca_node is not None and not lca_node.marked:
        lca_node = lca_node.parent
    
    # Nettoyer les marques
    current = n1
    while current is not None and current.marked:
        current.marked = False
        current = current.parent
    
    return lca_node
        
def print_path(path):
    if not path:
        print("Chemin vide")
        return
    
    print(f"Chemin de {path[0].data.start} à {path[-1].data.start}:")
    for i, node in enumerate(path):
        if hasattr(node, 'data') and hasattr(node.data, 'start'):
            node_type = "EXIT" if node.is_exit else "ROOM" if node.data.wall is None else "DOOR"
            print(f"  {i:2d}. {node_type:5s} à {node.data.start}")
        else:
            print(f"  {i:2d}. {node}")

#Attemps at finding the path, none work
"""
def find_path_final(n1, n2):
    if n1.piece_id == n2.piece_id:
        return []
    
    lca = lca_node_only(n1, n2)
    print(f"LCA de {n1.piece_id} et {n2.piece_id} est {lca.piece_id if lca else 'None'}")
    if lca is None or not hasattr(lca, 'door_id'):
        return []
    l_room,r_room = doors_pieces[lca.door_id]
    if (l_room == n1.piece_id and r_room == n2.piece_id) or (n1.piece_id == r_room and n2.piece_id == l_room) :
        return [lca.door_id]
    path = []
    
    # Explorer le côté gauche pour trouver n1
    left_path = []
    right_path = []
    if(l_room != n1.piece_id and r_room != n1.piece_id) :
        left_path = find_in_subtree(lca, n1, [])
    # Explorer le côté droit pour trouver n2
    if(r_room != n2.piece_id and l_room !=n2.piece_id) :
        right_path = find_in_subtree(lca, n2, [])
        
    # Combiner les chemins avec la porte du LCA au milieu
    return left_path[::-1] + right_path

def find_in_subtree(node, target, current_path):
    if node is None or node.door_id is None:
        return []
    
    l_room, r_room = doors_pieces[node.door_id]
    
    # Si c'est la cible, retourner la porte actuelle
    if l_room == target.piece_id or r_room == target.piece_id:
        for p in current_path :
            print(f"->{p}",end=" ")
        print(f"Noeud quand return {node.door_id}\n")
        return [node.door_id]  # Retourner seulement cette porte
    
    # Explorer récursivement le sous-arbre gauche
    left_result = []
    if node.left is not None and l_room != target.piece_id:
        left_result = find_in_subtree(node.left, target, current_path)
    
    # Explorer récursivement le sous-arbre droit
    right_result = []
    if node.right is not None and r_room != target.piece_id:
        right_result = find_in_subtree(node.right, target, current_path)
    
    l_room,r_room = doors_pieces[node.door_id]
    # Si on a trouvé la cible dans le sous-arbre gauche
    if left_result:
        # Ajouter la porte actuelle au début du chemin trouvé
        for d in left_result :
            if l_room in doors_pieces[d] or r_room in doors_pieces[d]:
                return left_result
        print(f"Ajout depuis gauche : {node.door_id} \n")
        return [node.door_id] + left_result
    
    # Si on a trouvé la cible dans le sous-arbre droit
    if right_result:
        print(f"Ajout depuis droite :{node.door_id} \n")
        for d in right_result :
            if l_room in doors_pieces[d] or r_room in doors_pieces[d]:
                return right_result
        # Ajouter la porte actuelle au début du chemin trouvé
        return [node.door_id] + right_result
    
    # Si rien n'a été trouvé
    return []


def find_path(n1,n2):
    if n1.piece_id == n2.piece_id:
        return []
    

    path = []
    lca = lca_node_only(n1,n2)


    l_room,r_room = doors_pieces[lca.door_id]

    if n1.piece_id == l_room.piece_id or n1.piece_id == r_room.piece_id :
        path.append(lca.door_id)
    if n2.piece_id == l_room.piece_id or n2.piece_id == r_room.piece_id :
        path.append(lca.door_id)
    


    if l_room.piece_id == n1.piece_id and r_room.piece_id == n2.piece_id:
        return [lca.door_id]
    if l_room.piece_id == n2.piece_id and r_room.piece_id == n1.piece_id:
        return [lca.door_id]
    
    left_path = []
    if l_room.piece_id != n1.piece_id and l_room.piece_id != n2.piece_id :
        left_path = find_path(n1,l_room)
    right_path = find_path(r_room,n2)
    return left_path + [lca] + right_path


def find_path(n1, n2):
    if n1.piece_id == n2.piece_id:
        return []
    
    lca = lca_node_only(n1, n2)
    if lca is None or not hasattr(lca, 'door_id'):
        return []
    
    l_room, r_room = doors_pieces[lca.door_id]
    
    # Cas direct : les nœuds sont directement connectés par le LCA
    if (l_room.piece_id == n1.piece_id and r_room.piece_id == n2.piece_id) or \
       (r_room.piece_id == n1.piece_id and l_room.piece_id == n2.piece_id):
        return [lca.door_id]
    
    # Déterminer de quel côté se trouve chaque nœud
    n1_in_left = is_in_subtree(lca.left, n1)
    n2_in_left = is_in_subtree(lca.left, n2)
    
    # VÉRIFICATION : les nœuds doivent être de part et d'autre
    # (sinon le LCA ne serait pas le vrai LCA)
    assert n1_in_left != n2_in_left, "n1 et n2 devraient être dans des sous-arbres différents du LCA"
    
    if n1_in_left:
        # n1 à gauche, n2 à droite
        left_path = find_path(n1, l_room)
        right_path = find_path(r_room, n2)
        return left_path + [lca.door_id] + right_path
    else:
        # n1 à droite, n2 à gauche
        left_path = find_path(n1, r_room)
        right_path = find_path(l_room, n2)
        return left_path + [lca.door_id] + right_path


def is_in_subtree(node, target):

    if node is None:
        return False
    if node.piece_id == target.piece_id:
        return True
    return is_in_subtree(node.left, target) or is_in_subtree(node.right, target)


def find_doors_path_simple(n1, n2):
    if n1.piece_id == n2.piece_id:
        return []
    
    # Trouver tous les ancêtres de n1
    ancestors_n1 = []
    current = n1
    while current:
        ancestors_n1.append(current)
        current = current.parent
    
    # Trouver tous les ancêtres de n2
    ancestors_n2 = []
    current = n2
    while current:
        ancestors_n2.append(current)
        current = current.parent
    
    # Trouver le LCA (dernier ancêtre commun)
    lca = None
    for a1, a2 in zip(reversed(ancestors_n1), reversed(ancestors_n2)):
        if a1 == a2:
            lca = a1
        else:
            break
    
    if not lca:
        return []
    
    # Collecter les portes en remontant de n1 au LCA
    doors_path = []
    current = n1
    while current != lca:
        if hasattr(current.parent, 'door_id'):
            door_id = current.parent.door_id
            # Vérifier que cette porte connecte bien les pièces attendues
            piece1, piece2 = doors_pieces[door_id]
            if current.piece_id in [piece1, piece2]:
                doors_path.append(door_id)
        current = current.parent
    
    # Collecter les portes en descendant du LCA à n2
    temp_doors = []
    current = lca
    
    def find_path_with_doors(current_node, target_node):
        if current_node == target_node:
            return True
        
        # Essayer le sous-arbre gauche
        if current_node.left:
            if find_path_with_doors(current_node.left, target_node):
                if hasattr(current_node, 'door_id'):
                    temp_doors.append(current_node.door_id)
                return True
        
        # Essayer le sous-arbre droit
        if current_node.right:
            if find_path_with_doors(current_node.right, target_node):
                if hasattr(current_node, 'door_id'):
                    temp_doors.append(current_node.door_id)
                return True
        
        return False
    
    find_path_with_doors(lca, n2)
    
    # Ajouter les portes de descente (dans l'ordre inverse)
    doors_path.extend(reversed(temp_doors))
    
    return doors_path

"""



os.system('cls' if os.name == 'nt' else 'clear')
root = divide(grid, 0, 0, width, height, choose_orientation(width, height))
#fix_exit(grid,width)
#display_maze(grid)
#print_tree(root)
node_test = root
while(node_test.left):
        node_test = node_test.left
node_start = root
while(node_start.right):
        node_start = node_start.right

display_maze(grid)
r1 = root.left
r3 = root.right
while r3.right:
    choix = random.randint(0,1)
    if choix == 0:
        if r3.left:
            r3 = r3.left
    else :
        if r3.right :
            r3= r3.right
while r1.left:
    r1 = r1.left
r3 = root
while r3.right :
    r3 = r3.right

#for i, (piece1, piece2) in enumerate(doors_pieces):
#    print(f"Porte {i} sépare les pièces {piece1.piece_id} et {piece2.piece_id}")

#print_tree(root)
#print(f"Path by doors(starting from bottom right room)")

#path = find_path(r1,r3)
print(f"Chemin de {r1.piece_id} à {r3.piece_id} :  \n")
#for p in path :
 #   print(p , end= " \n")


    #print(f"{n.data.door}-> ", end="")
print(f"\n{sys.argv[0]} {width} {height} ")