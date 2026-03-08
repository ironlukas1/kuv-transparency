from app.rpvs.client import RpvsClient

__all__ = ["RpvsClient", "RpvsPipeline"]


def __getattr__(name: str):
    if name == "RpvsPipeline":
        from app.rpvs.pipeline import RpvsPipeline

        return RpvsPipeline
    raise AttributeError(name)
