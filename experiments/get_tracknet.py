"""Install just the TrackNet detector from the upstream checkpoint archive."""

import hashlib
import urllib.request
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

import torch

EXPECTED = "8de68d34ea2457e368e22947f1309143d60a6a7f9ddccd31cd526d4c4571bcc4"
URL = "https://drive.usercontent.google.com/download?id=1CfzE87a0f6LhBp0kniSl1-89zaLCZ8cA&export=download&confirm=t"

if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        path = Path(directory) / "ckpts.zip"
        urllib.request.urlretrieve(URL, path)
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != EXPECTED:
                raise ValueError(
                    "Archive mismatch. Check the official TrackNetV3 release."
                )
        with zipfile.ZipFile(path) as z:
            model = z.extract("ckpts/TrackNet_best.pt", directory)
        state = torch.load(model, weights_only=True, map_location="cpu")["model"]
        torch.save(state, "models/tracknetv3.pt")
