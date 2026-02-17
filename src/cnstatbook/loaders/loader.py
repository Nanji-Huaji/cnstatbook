import pandas as pd
import pathlib
import json
import hashlib
from ..core import constants

class Loader:
    def __init__(self, file_path: str | pathlib.Path | None = None, data: pd.DataFrame | None = None, region_level: constants.RegionLevel | None = None):
        self.file_hash = None
        
        if file_path is not None:
            self.data = self.load_from_file(file_path)
            self.file_path = pathlib.Path(file_path)
            self.file_hash = self._calculate_file_hash(self.file_path)
        elif data is not None:
            self.data = data
            self.file_path = None
        elif region_level is not None:
            # RegionLevel values are presumed to be file paths if used here
            self.data = self.load_from_file(region_level.value)
            self.file_path = pathlib.Path(region_level.value)
            self.file_hash = self._calculate_file_hash(self.file_path)
        else:
            raise ValueError("Either file_path or data must be provided.")
        self.region_level = region_level

    def _calculate_file_hash(self, file_path: pathlib.Path) -> str:
        """Calculate SHA256 hash of a file."""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            # Read and update hash string value in blocks of 4K
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    def load_from_file(self, file_path: str | pathlib.Path) -> pd.DataFrame:
        file_path = pathlib.Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if file_path.suffix == '.xlsx':
            return pd.read_excel(file_path)
        elif file_path.suffix == '.csv':
            return pd.read_csv(file_path)
        elif file_path.suffix == '.json':
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return pd.DataFrame(data)
        else:
            raise ValueError(f"Unsupported file format: {file_path.suffix}")