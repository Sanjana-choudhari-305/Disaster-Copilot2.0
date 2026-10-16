# resources/routing.py

import heapq

def dijkstra(graph, start, end):
    """
    Computes the shortest path between a start and end node using Dijkstra's algorithm.
    Used for calculating safe evacuation routes away from danger zones.
    """
    queue = [(0, start)]
    distances = {node: float('inf') for node in graph}
    distances[start] = 0
    previous = {}

    while queue:
        cost, node = heapq.heappop(queue)
        
        if node == end:
            break
            
        for neighbor, weight in graph[node]:
            new_cost = cost + weight
            if new_cost < distances[neighbor]:
                distances[neighbor] = new_cost
                previous[neighbor] = node
                heapq.heappush(queue, (new_cost, neighbor))

    path = []
    current = end
    while current in previous:
        path.insert(0, current)
        current = previous[current]
    path.insert(0, start)
    
    return path