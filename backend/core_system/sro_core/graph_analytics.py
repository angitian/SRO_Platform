"""
Graph Analytics for SRO App V2

Reference: docs/DOMAIN_SCHEMA_MASTER.md - Entity Standardization, Knowledge Graph Integration Rules
Reference: docs/API_DOCUMENTATION.md#authentication-endpoints
Reference: docs/DEVELOPMENT_GUIDELINES.md#security-guidelines
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
import networkx as nx
import numpy as np
from collections import defaultdict

from .graph_builder import EntityType

logger = logging.getLogger(__name__)


@dataclass
class CentralityMetrics:
    """Centrality metrics for graph nodes"""
    degree_centrality: float
    betweenness_centrality: float
    closeness_centrality: float
    eigenvector_centrality: float
    pagerank: float
    katz_centrality: float


@dataclass
class PathAnalysis:
    """Path analysis results"""
    shortest_path: List[str]
    path_length: int
    path_weight: float
    alternative_paths: List[List[str]]
    connectivity_score: float


@dataclass
class CommunityInfo:
    """Community detection results"""
    community_id: int
    nodes: List[str]
    modularity_score: float
    internal_density: float
    external_connections: int


@dataclass
class GraphMetrics:
    """Overall graph metrics"""
    node_count: int
    edge_count: int
    density: float
    clustering_coefficient: float
    average_path_length: float
    diameter: int
    connected_components: int
    largest_component_size: int
    assortativity: float


class CentralityMeasure(Enum):
    """Types of centrality measures"""
    DEGREE = "degree"
    BETWEENNESS = "betweenness"
    CLOSENESS = "closeness"
    EIGENVECTOR = "eigenvector"
    PAGERANK = "pagerank"
    KATZ = "katz"


class PathFindingAlgorithm(Enum):
    """Path finding algorithms"""
    SHORTEST = "shortest"
    ALL_SHORTEST = "all_shortest"
    K_SHORTEST = "k_shortest"
    DIJKSTRA = "dijkstra"
    ASTAR = "astar"


class CommunityDetectionAlgorithm(Enum):
    """Community detection algorithms"""
    LOUVAIN = "louvain"
    GIRVAN_NEWMAN = "girvan_newman"
    GREEDY_MODULARITY = "greedy_modularity"
    LABEL_PROPAGATION = "label_propagation"


class GraphAnalytics:
    """Graph analysis tools for knowledge graphs"""
    
    def __init__(self, graph: nx.DiGraph):
        self.graph = graph
        self.undirected_graph = graph.to_undirected()
        self._centrality_cache = {}
        self._path_cache = {}
        self._community_cache = {}
        
        # Integration rules from DOMAIN_SCHEMA_MASTER.md
        self.integration_rules = {
            "weight_threshold": 0.3,
            "confidence_threshold": 0.5,
            "max_path_length": 10,
            "min_community_size": 3,
            "centrality_normalization": True
        }
    
    async def calculate_centrality_measures(
        self, 
        nodes: Optional[List[str]] = None,
        measures: Optional[List[CentralityMeasure]] = None
    ) -> Dict[str, CentralityMetrics]:
        """Calculate centrality measures for nodes"""
        if measures is None:
            measures = list(CentralityMeasure)
        
        if nodes is None:
            nodes = list(self.graph.nodes())
        
        results = {}
        
        for node in nodes:
            if not self.graph.has_node(node):
                continue
            
            metrics = CentralityMetrics(
                degree_centrality=0.0,
                betweenness_centrality=0.0,
                closeness_centrality=0.0,
                eigenvector_centrality=0.0,
                pagerank=0.0,
                katz_centrality=0.0
            )
            
            # Degree centrality
            if CentralityMeasure.DEGREE in measures:
                try:
                    metrics.degree_centrality = nx.degree_centrality(self.graph).get(node, 0.0)
                except Exception as e:
                    logger.warning(f"Failed to calculate degree centrality for {node}: {e}")
            
            # Betweenness centrality
            if CentralityMeasure.BETWEENNESS in measures:
                try:
                    betweenness = nx.betweenness_centrality(self.graph, k=min(100, len(self.graph.nodes())))
                    metrics.betweenness_centrality = betweenness.get(node, 0.0)
                except Exception as e:
                    logger.warning(f"Failed to calculate betweenness centrality for {node}: {e}")
            
            # Closeness centrality
            if CentralityMeasure.CLOSENESS in measures:
                try:
                    closeness = nx.closeness_centrality(self.graph)
                    metrics.closeness_centrality = closeness.get(node, 0.0)
                except Exception as e:
                    logger.warning(f"Failed to calculate closeness centrality for {node}: {e}")
            
            # Eigenvector centrality
            if CentralityMeasure.EIGENVECTOR in measures:
                try:
                    eigenvector = nx.eigenvector_centrality_numpy(self.graph, max_iter=100)
                    metrics.eigenvector_centrality = eigenvector.get(node, 0.0)
                except Exception as e:
                    logger.warning(f"Failed to calculate eigenvector centrality for {node}: {e}")
            
            # PageRank
            if CentralityMeasure.PAGERANK in measures:
                try:
                    pagerank = nx.pagerank(self.graph, alpha=0.85)
                    metrics.pagerank = pagerank.get(node, 0.0)
                except Exception as e:
                    logger.warning(f"Failed to calculate PageRank for {node}: {e}")
            
            # Katz centrality
            if CentralityMeasure.KATZ in measures:
                try:
                    katz = nx.katz_centrality_numpy(self.graph, alpha=0.1)
                    metrics.katz_centrality = katz.get(node, 0.0)
                except Exception as e:
                    logger.warning(f"Failed to calculate Katz centrality for {node}: {e}")
            
            results[node] = metrics
        
        return results
    
    async def find_paths(
        self,
        source: str,
        target: str,
        algorithm: PathFindingAlgorithm = PathFindingAlgorithm.SHORTEST,
        k: int = 3,
        weight_attribute: str = "weight"
    ) -> PathAnalysis:
        """Find paths between nodes using specified algorithm"""
        if not self.graph.has_node(source) or not self.graph.has_node(target):
            raise ValueError("Source or target node not found in graph")
        
        try:
            if algorithm == PathFindingAlgorithm.SHORTEST:
                path = nx.shortest_path(self.graph, source, target, weight=weight_attribute)
                path_length = nx.shortest_path_length(self.graph, source, target, weight=weight_attribute)
                path_weight = self._calculate_path_weight(path, weight_attribute)
                alternative_paths = []
                
            elif algorithm == PathFindingAlgorithm.ALL_SHORTEST:
                paths = list(nx.all_shortest_paths(self.graph, source, target, weight=weight_attribute))
                path = paths[0] if paths else []
                path_length = nx.shortest_path_length(self.graph, source, target, weight=weight_attribute)
                path_weight = self._calculate_path_weight(path, weight_attribute)
                alternative_paths = paths[1:] if len(paths) > 1 else []
                
            elif algorithm == PathFindingAlgorithm.K_SHORTEST:
                paths = list(nx.shortest_simple_paths(self.graph, source, target, weight=weight_attribute))
                paths = paths[:k]
                path = paths[0] if paths else []
                path_length = len(path) - 1 if path else 0
                path_weight = self._calculate_path_weight(path, weight_attribute)
                alternative_paths = paths[1:] if len(paths) > 1 else []
                
            elif algorithm == PathFindingAlgorithm.DIJKSTRA:
                path = nx.dijkstra_path(self.graph, source, target, weight=weight_attribute)
                path_length = nx.dijkstra_path_length(self.graph, source, target, weight=weight_attribute)
                path_weight = path_length
                alternative_paths = []
                
            else:
                raise ValueError(f"Unsupported algorithm: {algorithm}")
            
            # Calculate connectivity score
            connectivity_score = self._calculate_connectivity_score(source, target)
            
            return PathAnalysis(
                shortest_path=path,
                path_length=path_length,
                path_weight=path_weight,
                alternative_paths=alternative_paths,
                connectivity_score=connectivity_score
            )
            
        except nx.NetworkXNoPath:
            return PathAnalysis(
                shortest_path=[],
                path_length=float('inf'),
                path_weight=float('inf'),
                alternative_paths=[],
                connectivity_score=0.0
            )
        except Exception as e:
            logger.error(f"Path finding failed: {e}")
            raise
    
    async def detect_communities(
        self,
        algorithm: CommunityDetectionAlgorithm = CommunityDetectionAlgorithm.LOUVAIN,
        min_size: Optional[int] = None
    ) -> List[CommunityInfo]:
        """Detect communities in the graph"""
        if min_size is None:
            min_size = self.integration_rules["min_community_size"]
        
        try:
            if algorithm == CommunityDetectionAlgorithm.LOUVAIN:
                # Use python-louvain if available, otherwise use greedy modularity
                try:
                    import community as community_louvain
                    partition = community_louvain.best_partition(self.undirected_graph)
                except ImportError:
                    logger.warning("python-louvain not available, using greedy modularity")
                    partition = self._greedy_modularity_communities()
                    
            elif algorithm == CommunityDetectionAlgorithm.GIRVAN_NEWMAN:
                communities_generator = nx.community.girvan_newman(self.undirected_graph)
                partition = {}
                for i, community in enumerate(next(communities_generator)):
                    for node in community:
                        partition[node] = i
                        
            elif algorithm == CommunityDetectionAlgorithm.GREEDY_MODULARITY:
                partition = self._greedy_modularity_communities()
                
            elif algorithm == CommunityDetectionAlgorithm.LABEL_PROPAGATION:
                communities = nx.community.label_propagation_communities(self.undirected_graph)
                partition = {}
                for i, community in enumerate(communities):
                    for node in community:
                        partition[node] = i
            
            else:
                raise ValueError(f"Unsupported algorithm: {algorithm}")
            
            # Convert partition to CommunityInfo objects
            community_groups = defaultdict(list)
            for node, community_id in partition.items():
                community_groups[community_id].append(node)
            
            results = []
            for community_id, nodes in community_groups.items():
                if len(nodes) < min_size:
                    continue
                
                # Calculate community metrics
                modularity_score = self._calculate_modularity(partition, community_id)
                internal_density = self._calculate_internal_density(nodes)
                external_connections = self._calculate_external_connections(nodes)
                
                community_info = CommunityInfo(
                    community_id=community_id,
                    nodes=nodes,
                    modularity_score=modularity_score,
                    internal_density=internal_density,
                    external_connections=external_connections
                )
                results.append(community_info)
            
            # Sort by modularity score
            results.sort(key=lambda x: x.modularity_score, reverse=True)
            
            return results
            
        except Exception as e:
            logger.error(f"Community detection failed: {e}")
            return []
    
    async def calculate_graph_metrics(self) -> GraphMetrics:
        """Calculate overall graph metrics"""
        try:
            node_count = len(self.graph.nodes())
            edge_count = len(self.graph.edges())
            
            if node_count == 0:
                return GraphMetrics(
                    node_count=0, edge_count=0, density=0.0,
                    clustering_coefficient=0.0, average_path_length=0.0,
                    diameter=0, connected_components=0,
                    largest_component_size=0, assortativity=0.0
                )
            
            # Basic metrics
            density = nx.density(self.graph)
            
            # Clustering coefficient
            clustering_coefficient = nx.average_clustering(self.undirected_graph)
            
            # Connected components
            connected_components = nx.number_connected_components(self.undirected_graph)
            largest_component = max(nx.connected_components(self.undirected_graph), key=len)
            largest_component_size = len(largest_component)
            
            # Path length and diameter (for largest component)
            if largest_component_size > 1:
                largest_subgraph = self.undirected_graph.subgraph(largest_component)
                average_path_length = nx.average_shortest_path_length(largest_subgraph)
                diameter = nx.diameter(largest_subgraph)
            else:
                average_path_length = 0.0
                diameter = 0
            
            # Assortativity (degree correlation)
            try:
                assortativity = nx.degree_assortativity_coefficient(self.graph)
            except Exception:
                assortativity = 0.0
            
            return GraphMetrics(
                node_count=node_count,
                edge_count=edge_count,
                density=density,
                clustering_coefficient=clustering_coefficient,
                average_path_length=average_path_length,
                diameter=diameter,
                connected_components=connected_components,
                largest_component_size=largest_component_size,
                assortativity=assortativity
            )
            
        except Exception as e:
            logger.error(f"Graph metrics calculation failed: {e}")
            raise
    
    async def get_node_neighborhood(
        self,
        node: str,
        radius: int = 2,
        include_weights: bool = True
    ) -> Dict[str, Any]:
        """Get neighborhood of a node"""
        if not self.graph.has_node(node):
            raise ValueError(f"Node {node} not found in graph")
        
        try:
            # Get nodes within radius
            neighborhood_nodes = set([node])
            current_layer = {node}
            
            for r in range(radius):
                next_layer = set()
                for current_node in current_layer:
                    neighbors = set(self.graph.neighbors(current_node))
                    next_layer.update(neighbors)
                neighborhood_nodes.update(next_layer)
                current_layer = next_layer
            
            # Get subgraph
            subgraph = self.graph.subgraph(neighborhood_nodes)
            
            # Analyze neighborhood
            result = {
                "center_node": node,
                "radius": radius,
                "total_nodes": len(neighborhood_nodes),
                "direct_neighbors": list(self.graph.neighbors(node)),
                "node_degrees": dict(subgraph.degree()),
                "subgraph_density": nx.density(subgraph)
            }
            
            if include_weights:
                edge_weights = []
                for u, v, data in subgraph.edges(data=True):
                    weight = data.get("weight", 1.0)
                    edge_weights.append(weight)
                
                result.update({
                    "edge_weights": edge_weights,
                    "average_weight": np.mean(edge_weights) if edge_weights else 0.0,
                    "weight_distribution": self._calculate_weight_distribution(edge_weights)
                })
            
            return result
            
        except Exception as e:
            logger.error(f"Neighborhood analysis failed: {e}")
            raise
    
    async def find_influential_nodes(
        self,
        method: CentralityMeasure = CentralityMeasure.PAGERANK,
        top_k: int = 10,
        entity_types: Optional[List[EntityType]] = None
    ) -> List[Tuple[str, float]]:
        """Find most influential nodes in the graph"""
        try:
            # Calculate centrality for all nodes
            centrality_measures = await self.calculate_centrality_measures(measures=[method])
            
            # Filter by entity type if specified
            if entity_types:
                filtered_measures = {}
                for node_id, metrics in centrality_measures.items():
                    # Get node type from graph attributes
                    node_type = self.graph.nodes[node_id].get("type")
                    if node_type in [et.value for et in entity_types]:
                        filtered_measures[node_id] = metrics
                centrality_measures = filtered_measures
            
            # Extract centrality values
            centrality_values = []
            for node_id, metrics in centrality_measures.items():
                if method == CentralityMeasure.DEGREE:
                    value = metrics.degree_centrality
                elif method == CentralityMeasure.BETWEENNESS:
                    value = metrics.betweenness_centrality
                elif method == CentralityMeasure.CLOSENESS:
                    value = metrics.closeness_centrality
                elif method == CentralityMeasure.EIGENVECTOR:
                    value = metrics.eigenvector_centrality
                elif method == CentralityMeasure.PAGERANK:
                    value = metrics.pagerank
                elif method == CentralityMeasure.KATZ:
                    value = metrics.katz_centrality
                else:
                    value = 0.0
                
                centrality_values.append((node_id, value))
            
            # Sort by centrality value and return top k
            centrality_values.sort(key=lambda x: x[1], reverse=True)
            return centrality_values[:top_k]
            
        except Exception as e:
            logger.error(f"Influential nodes analysis failed: {e}")
            return []
    
    async def generate_visualization_data(
        self,
        layout: str = "spring",
        include_weights: bool = True,
        include_communities: bool = False
    ) -> Dict[str, Any]:
        """Generate data for graph visualization"""
        try:
            # Calculate layout
            if layout == "spring":
                pos = nx.spring_layout(self.graph, weight="weight" if include_weights else None)
            elif layout == "circular":
                pos = nx.circular_layout(self.graph)
            elif layout == "random":
                pos = nx.random_layout(self.graph)
            elif layout == "shell":
                pos = nx.shell_layout(self.graph)
            else:
                pos = nx.spring_layout(self.graph)
            
            # Prepare node data
            nodes = []
            for node_id in self.graph.nodes():
                node_data = self.graph.nodes[node_id]
                nodes.append({
                    "id": node_id,
                    "label": node_data.get("name", node_id),
                    "type": node_data.get("type", "unknown"),
                    "x": float(pos[node_id][0]),
                    "y": float(pos[node_id][1]),
                    "size": node_data.get("degree_centrality", 1.0) * 20 + 10,
                    "color": self._get_node_color(node_data.get("type", "unknown"))
                })
            
            # Prepare edge data
            edges = []
            for u, v, data in self.graph.edges(data=True):
                edge_data = {
                    "source": u,
                    "target": v,
                    "relationship": data.get("relationship_type", "related_to"),
                    "weight": data.get("weight", 1.0),
                    "confidence": data.get("confidence", 1.0)
                }
                
                if include_weights:
                    edge_data["width"] = data.get("weight", 1.0) * 3 + 1
                
                edges.append(edge_data)
            
            visualization_data = {
                "nodes": nodes,
                "edges": edges,
                "layout": layout,
                "metadata": {
                    "node_count": len(nodes),
                    "edge_count": len(edges),
                    "include_weights": include_weights,
                    "include_communities": include_communities
                }
            }
            
            # Add community information if requested
            if include_communities:
                communities = await self.detect_communities()
                community_mapping = {}
                for community in communities:
                    for node in community.nodes:
                        community_mapping[node] = community.community_id
                
                for node in visualization_data["nodes"]:
                    node["community"] = community_mapping.get(node["id"], -1)
            
            return visualization_data
            
        except Exception as e:
            logger.error(f"Visualization data generation failed: {e}")
            raise
    
    def _calculate_path_weight(self, path: List[str], weight_attribute: str) -> float:
        """Calculate total weight of a path"""
        if len(path) < 2:
            return 0.0
        
        total_weight = 0.0
        for i in range(len(path) - 1):
            u, v = path[i], path[i + 1]
            if self.graph.has_edge(u, v):
                edge_data = self.graph.get_edge_data(u, v)
                weight = edge_data.get(weight_attribute, 1.0)
                total_weight += weight
        
        return total_weight
    
    def _calculate_connectivity_score(self, source: str, target: str) -> float:
        """Calculate connectivity score between two nodes"""
        try:
            # Number of common neighbors
            source_neighbors = set(self.graph.neighbors(source))
            target_neighbors = set(self.graph.neighbors(target))
            common_neighbors = len(source_neighbors & target_neighbors)
            
            # Jaccard similarity
            union_neighbors = len(source_neighbors | target_neighbors)
            jaccard_similarity = common_neighbors / union_neighbors if union_neighbors > 0 else 0.0
            
            # Preferential attachment score
            source_degree = self.graph.degree(source)
            target_degree = self.graph.degree(target)
            preferential_score = source_degree * target_degree
            
            # Combine scores
            connectivity_score = (jaccard_similarity * 0.7 + 
                               min(preferential_score / 1000, 1.0) * 0.3)
            
            return connectivity_score
            
        except Exception:
            return 0.0
    
    def _greedy_modularity_communities(self) -> Dict[str, int]:
        """Greedy modularity community detection"""
        communities = nx.community.greedy_modularity_communities(self.undirected_graph)
        partition = {}
        for i, community in enumerate(communities):
            for node in community:
                partition[node] = i
        return partition
    
    def _calculate_modularity(self, partition: Dict[str, int], community_id: int) -> float:
        """Calculate modularity score for a community"""
        try:
            # Convert partition to community list format
            community_nodes = [node for node, cid in partition.items() if cid == community_id]
            if len(community_nodes) < 2:
                return 0.0
            
            # Calculate modularity
            modularity = nx.algorithms.community.modularity(
                self.undirected_graph, 
                [set(community_nodes)]
            )
            
            return modularity
            
        except Exception:
            return 0.0
    
    def _calculate_internal_density(self, nodes: List[str]) -> float:
        """Calculate internal density of a community"""
        if len(nodes) < 2:
            return 0.0
        
        subgraph = self.undirected_graph.subgraph(nodes)
        return nx.density(subgraph)
    
    def _calculate_external_connections(self, nodes: List[str]) -> int:
        """Calculate number of external connections for a community"""
        external_connections = 0
        node_set = set(nodes)
        
        for node in nodes:
            for neighbor in self.undirected_graph.neighbors(node):
                if neighbor not in node_set:
                    external_connections += 1
        
        return external_connections
    
    def _calculate_weight_distribution(self, weights: List[float]) -> Dict[str, float]:
        """Calculate weight distribution statistics"""
        if not weights:
            return {"min": 0.0, "max": 0.0, "mean": 0.0, "std": 0.0}
        
        return {
            "min": float(np.min(weights)),
            "max": float(np.max(weights)),
            "mean": float(np.mean(weights)),
            "std": float(np.std(weights))
        }
    
    def _get_node_color(self, entity_type: str) -> str:
        """Get color for node based on entity type"""
        color_map = {
            "person": "#FF6B6B",
            "organization": "#4ECDC4",
            "location": "#45B7D1",
            "concept": "#96CEB4",
            "method": "#FFEAA7",
            "tool": "#DDA0DD",
            "outcome": "#98D8C8",
            "process": "#F7DC6F",
            "resource": "#85C1E2",
            "unknown": "#95A5A6"
        }
        return color_map.get(entity_type, "#95A5A6")
