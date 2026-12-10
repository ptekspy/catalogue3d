from dataclasses import dataclass
from enum import StrEnum


class JobKind(StrEnum):
    BOUNDING_BOX = "bounding_box"
    DEPTH_HEATMAP = "depth_heatmap"


@dataclass(frozen=True)
class ArtifactFormat:
    path: str
    filename: str
    media_type: str
    units: str
    url_key: str


OUTPUTS = {
    JobKind.BOUNDING_BOX: ArtifactFormat(
        "model.stl", "bounding-box-mm.stl", "model/stl", "mm", "model_url"
    ),
    JobKind.DEPTH_HEATMAP: ArtifactFormat(
        "heatmap.png", "relative-depth.png", "image/png", "relative", "heatmap_url"
    ),
}


@dataclass(frozen=True)
class Submission:
    kind: JobKind
    payload: bytes


@dataclass(frozen=True)
class Job:
    id: str
    kind: JobKind
    state: str
    reason: str | None
    artifact: bytes | None

    def status(self) -> dict:
        output = OUTPUTS[self.kind]
        fields = {"id": self.id, "state": self.state, "model_kind": self.kind.value,
                  "units": output.units}
        if self.reason:
            fields["reason"] = self.reason
        if self.state == "ready":
            fields[output.url_key] = f"/jobs/{self.id}/{output.path}"
        return fields
