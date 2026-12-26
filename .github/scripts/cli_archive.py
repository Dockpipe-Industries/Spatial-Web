"""Bounded extraction for the one-member pinned Dockpipe CLI archive."""
import gzip
import tarfile

MAX_EXECUTABLE_BYTES = 256 << 20


def extract_executable(archive, destination):
    # Read the fixed header directly. Generic tar readers may allocate unbounded
    # GNU/PAX extension metadata before returning their first visible member.
    with gzip.open(archive, "rb") as stream:
        header = stream.read(512)
        if len(header) != 512:
            raise ValueError("Release archive has no complete tar header")
        member = tarfile.TarInfo.frombuf(header, "utf-8", "strict")
        if member.name != "dockpipe" or member.type not in {tarfile.REGTYPE, tarfile.AREGTYPE} or member.linkname:
            raise ValueError("Release archive must contain one regular dockpipe member")
        if member.size <= 0 or member.size > MAX_EXECUTABLE_BYTES:
            raise ValueError("DockPipe executable exceeds its 256 MiB size contract")
        with destination.open("xb") as output:
            remaining = member.size
            while remaining:
                block = stream.read(min(1 << 20, remaining))
                if not block:
                    raise ValueError("Truncated release executable")
                output.write(block)
                remaining -= len(block)
        padding_size = (-member.size) % 512
        if stream.read(padding_size) != b"\0" * padding_size:
            raise ValueError("Release archive has invalid member padding")
        # Standard tar records are 10 KiB. After the sole member, only the two
        # zero end blocks and record padding are accepted, with bounded inflate.
        tail = stream.read(10241)
        if len(tail) < 1024 or len(tail) > 10240 or any(tail):
            raise ValueError("Release archive contains unlisted members or invalid termination")
    destination.chmod(0o755)

