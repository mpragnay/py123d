from pathlib import Path
from typing import List, Sequence, Union

from py123d.conversion.abstract_dataset_converter import AbstractDatasetConverter
from py123d.conversion.dataset_converter_config import DatasetConverterConfig
from py123d.conversion.log_writer.abstract_log_writer import AbstractLogWriter
from py123d.conversion.map_writer.abstract_map_writer import AbstractMapWriter
from py123d.conversion.utils.map_utils.opendrive.opendrive_map_conversion import convert_xodr_map
from py123d.datatypes.metadata import MapMetadata, LogMetadata
from py123d.datatypes.time import TimePoint


class CarlaXODRConverter(AbstractDatasetConverter):
    """Minimal dataset converter for standalone CARLA OpenDRIVE (.xodr) maps.

    This converter treats each provided XODR file as a separate map and performs only map conversion.
    Log conversion is not supported (returns zero logs).
    """

    def __init__(
        self,
        xodr_files: Sequence[Union[str, Path]],
        dataset_converter_config: DatasetConverterConfig,
    ) -> None:
        super().__init__(dataset_converter_config)
        assert len(xodr_files) > 0, "Provide at least one XODR file path."
        self._xodr_paths: List[Path] = []
        for f in xodr_files:
            p = Path(f)
            if not p.exists():
                raise FileNotFoundError(f"XODR file not found: {p}")
            self._xodr_paths.append(p)

    def get_number_of_maps(self) -> int:
        return len(self._xodr_paths)

    def get_number_of_logs(self) -> int:
        # Mirror maps: one synthetic log per map to allow Arrow output.
        return len(self._xodr_paths)

    def convert_map(self, map_index: int, map_writer: AbstractMapWriter) -> None:
        xodr_path = self._xodr_paths[map_index]
        map_metadata = MapMetadata(
            dataset="carla-xodr",
            split="maps",
            log_name=xodr_path.stem,
            location=xodr_path.stem,
            map_has_z=True,
            map_is_local=True,
        )
        needs_writing = map_writer.reset(self.dataset_converter_config, map_metadata)
        if needs_writing:
            convert_xodr_map(xordr_file=xodr_path, map_writer=map_writer)
        map_writer.close()

    def convert_log(self, log_index: int, log_writer: AbstractLogWriter) -> None:  # pragma: no cover
        # Minimal synthetic log: single timestamp, no ego/sensors/detections.
        xodr_path = self._xodr_paths[log_index]
        map_metadata = MapMetadata(
            dataset="carla-xodr",
            split="maps",
            log_name=xodr_path.stem,
            location=xodr_path.stem,
            map_has_z=True,
            map_is_local=True,
        )
        log_metadata = LogMetadata(
            dataset="carla-xodr",
            split="carla-xodr",  # logs stored under this split
            log_name=xodr_path.stem,
            location=xodr_path.stem,
            timestep_seconds=1.0,
            map_metadata=map_metadata,
        )
        needs_writing = log_writer.reset(self.dataset_converter_config, log_metadata)
        if needs_writing:
            # Single frame at t=0 us
            log_writer.write(timestamp=TimePoint.from_us(0))
        log_writer.close()
