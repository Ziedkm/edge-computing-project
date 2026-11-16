"""Provide the edge-cloud simulation package and its installed version identifier."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("edge-computing-project")
except PackageNotFoundError:
    __version__ = "0+unknown"
