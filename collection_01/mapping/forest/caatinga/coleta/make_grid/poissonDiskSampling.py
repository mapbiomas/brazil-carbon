import numpy as np
from scipy.spatial.distance import cdist

def split_grid_poisson_disk(rows, cols, test_ratio=0.3):
    total_cells = rows * cols
    n_test = int(round(total_cells * test_ratio))
    
    # Lista de coordenadas de todas as células: [[0,0], [0,1], ..., [rows-1, cols-1]]
    all_coords = np.array([[r, c] for r in range(rows) for c in range(cols)])
    
    # Raio inicial estimado para espalhar uniformemente n_test pontos na grade
    # Área por ponto ~= (rows * cols) / n_test
    r = np.sqrt((rows * cols) / (n_test * np.pi)) * 1.5
    
    test_indices = []
    available = list(range(total_cells))
    np.random.shuffle(available)
    
    # 1. Fase de seleção com distância mínima r (Poisson Disk)
    while r >= 1.0 and len(test_indices) < n_test:
        for idx in available:
            if len(test_indices) >= n_test:
                break
            
            coord = all_coords[idx]
            if not test_indices:
                test_indices.append(idx)
            else:
                chosen_coords = all_coords[test_indices]
                dists = np.linalg.norm(chosen_coords - coord, axis=1)
                # Só aceita se estiver a pelo menos distância r de todos os já escolhidos
                if np.all(dists >= r):
                    test_indices.append(idx)
                    
        # Relaxa o raio caso a grade ainda precise de mais pontos para bater a meta
        r *= 0.85
        available = [i for i in available if i not in test_indices]

    # 2. Se ainda faltar algum ponto devido a restrições de borda, preenche maximizando distância
    while len(test_indices) < n_test and available:
        chosen_coords = all_coords[test_indices]
        avail_coords = all_coords[available]
        # Distância mínima de cada ponto disponível até o conjunto de teste atual
        min_dists = cdist(avail_coords, chosen_coords).min(axis=1)
        best_pick_pos = np.argmax(min_dists)
        
        test_indices.append(available.pop(best_pick_pos))

    # 3. Monta a matriz final: 0 = Treino (70%), 1 = Teste (30%)
    grid = np.zeros((rows, cols), dtype=int)
    for idx in test_indices:
        r, c = all_coords[idx]
        grid[r, c] = 1

    return grid

# Exemplo de uso em uma grade 10x10
grid = split_grid_poisson_disk(rows=10, cols=10, test_ratio=0.3)
print(f"Total Teste (1s): {np.sum(grid == 1)} (30%)")
print(f"Total Treino (0s): {np.sum(grid == 0)} (70%)\n")
print(grid)