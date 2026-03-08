import importlib

BaseModel = importlib.import_module("pydantic").BaseModel


class NodeData(BaseModel):
    id: str
    label: str
    type: str
    kuv_type: str | None = None


class EdgeData(BaseModel):
    source: str
    target: str
    relationship: str


class GraphNode(BaseModel):
    data: NodeData


class GraphEdge(BaseModel):
    data: EdgeData


class GraphResponse(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
