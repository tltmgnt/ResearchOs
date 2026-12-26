# ResearchOS artifact integrity verifier

`tect_runtime.artifact_integrity.verify_artifact` computes SHA-256 over the **actual bytes** of a local evidence artifact and compares that digest with the declared value.

## Example

```python
from tect_runtime.artifact_integrity import verify_artifact

result = verify_artifact(
    artifact_root="research_artifacts",
    relative_path="experiment-17/results.json",
    expected_sha256="0123456789abcdef" * 4,
)
if result["status"] != "VERIFIED":
    raise RuntimeError(f"Evidence integrity gate did not pass: {result}")
```

## Dispositions

| Status | Meaning |
|---|---|
| VERIFIED | The computed digest of the bytes read matches the expected SHA-256. |
| MISMATCH | The bytes were read, but their digest differs. |
| UNAVAILABLE | The root, path, or artifact could not be accessed or read. |
| UNSUPPORTED | The digest, path, file type, symlink, or platform safe-open capability is unsupported. |
| NOT_CHECKED | Reserved for orchestration layers that intentionally skip verification; this function does not emit it. |

## Security behavior

- Only relative paths beneath the configured artifact root are accepted.
- Parent traversal and absolute paths are rejected.
- Symlinks are rejected at every component, including links that point back inside the root.
- Descriptor-relative opens with no-follow flags avoid a resolve-then-open symlink swap for path components.
- Only regular files are hashed.
- The file is streamed in 1 MiB chunks; it is not loaded fully into memory.
- Platforms without descriptor-relative no-follow opens fail closed with UNSUPPORTED.

## Assurance boundary

`VERIFIED` means only that the bytes read match the supplied digest. It does **not** authenticate who created the artifact, establish chain of custody, prove the artifact is the correct experiment output, validate the experiment, or establish scientific truth. The expected digest itself must come from a separately governed and trusted record. This local verifier does not retrieve remote URLs or infer immutable identity from an ETag.

## Tests

```sh
python -m pytest tests/test_artifact_integrity.py -q
```

The tests cover exact byte matching, tampering, missing files, path traversal, absolute paths, symlink rejection, directories, and malformed digests.