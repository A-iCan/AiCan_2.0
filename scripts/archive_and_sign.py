#!/usr/bin/env python3
"""
URR Bundle Archive and Sign Script

Creates immutable provenance archives of URR bundles with optional
cryptographic signing. Collects specified artifact paths, creates a
tar.gz archive, computes SHA256 hash, and optionally signs the hash
with an RSA private key.

Usage:
    python archive_and_sign.py <artifact1> [artifact2 ...] \\
        [--name <archive_name>]

Environment Variables:
    ORCHESTRATOR_PRIVATE_KEY: Path to PEM-encoded RSA private key
                              for signing
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional


def calculate_sha256(filepath: Path) -> str:
    """Calculate SHA256 checksum of a file"""
    sha256_hash = hashlib.sha256()
    with open(filepath, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def create_archive(artifact_paths: List[Path], output_dir: Path, archive_name: str) -> Path:
    """
    Create a tar.gz archive of the specified artifacts.

    Args:
        artifact_paths: List of paths to include in the archive
        output_dir: Directory where the archive will be created
        archive_name: Base name for the archive (without extension)

    Returns:
        Path to the created archive
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    archive_path = output_dir / f"{archive_name}.tar.gz"

    print(f"📦 Creating archive: {archive_path}")

    with tarfile.open(archive_path, "w:gz") as tar:
        for artifact_path in artifact_paths:
            if not artifact_path.exists():
                print(f"⚠️  Warning: {artifact_path} does not exist, skipping")
                continue

            # Use the artifact's basename as the archive name to avoid deep paths
            arcname = artifact_path.name
            tar.add(artifact_path, arcname=arcname)
            print(f"  ✓ Added: {artifact_path}")

    file_size = archive_path.stat().st_size
    print(f"✅ Archive created: {file_size / 1024:.2f} KB")

    return archive_path


def sign_file(file_path: Path, private_key_path: Path) -> Optional[str]:
    """
    Sign a file using OpenSSL with RSA private key.

    Args:
        file_path: Path to the file to sign
        private_key_path: Path to the PEM-encoded RSA private key

    Returns:
        Base64-encoded signature string, or None if signing fails
    """
    try:
        # Use openssl to sign the file
        result = subprocess.run(
            [
                "openssl",
                "dgst",
                "-sha256",
                "-sign",
                str(private_key_path),
                str(file_path),
            ],
            capture_output=True,
            check=True,
        )

        # Return base64-encoded signature
        import base64

        signature = base64.b64encode(result.stdout).decode("utf-8")
        return signature

    except subprocess.CalledProcessError as e:
        print(f"❌ Signing failed: {e.stderr.decode('utf-8')}")
        return None
    except FileNotFoundError:
        print("❌ OpenSSL not found in PATH")
        return None
    except Exception as e:
        print(f"❌ Signing error: {e}")
        return None


def save_manifest(
    manifest_path: Path,
    archive_path: Path,
    hash_value: str,
    signature: Optional[str],
    artifact_paths: List[Path],
) -> None:
    """
    Save archive metadata to manifest JSON file.

    Args:
        manifest_path: Path where the manifest will be saved
        archive_path: Path to the created archive
        hash_value: SHA256 hash of the archive
        signature: Optional cryptographic signature
        artifact_paths: List of original artifact paths
    """
    manifest = {
        "archive": str(archive_path.absolute()),
        "archive_name": archive_path.name,
        "sha256": hash_value,
        "signed": signature is not None,
        "signature": signature,
        "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "artifacts": [str(p.absolute()) for p in artifact_paths if p.exists()],
        "artifact_count": len([p for p in artifact_paths if p.exists()]),
    }

    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"📋 Manifest saved: {manifest_path}")


def main():
    """Main function for archive and sign script"""
    parser = argparse.ArgumentParser(
        description="Archive and sign URR bundles for immutable provenance"
    )
    parser.add_argument(
        "artifacts",
        nargs="+",
        help="Paths to artifacts to include in the archive",
    )
    parser.add_argument(
        "--name",
        default=None,
        help="Custom archive name (default: urr_bundle_<timestamp>)",
    )
    parser.add_argument(
        "--output-dir",
        default="artifacts/archives",
        help="Output directory for archives (default: artifacts/archives)",
    )

    args = parser.parse_args()

    # Get repository root (script is in scripts/ directory)
    script_dir = Path(__file__).parent
    repo_root = script_dir.parent

    # Convert artifact paths to Path objects
    artifact_paths = [Path(p) for p in args.artifacts]

    # Verify at least one artifact exists
    existing_artifacts = [p for p in artifact_paths if p.exists()]
    if not existing_artifacts:
        print("❌ Error: No valid artifact paths provided")
        sys.exit(1)

    # Generate archive name
    if args.name:
        archive_name = args.name
    else:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        archive_name = f"urr_bundle_{timestamp}"

    # Setup output directory
    output_dir = repo_root / args.output_dir

    print("🚀 URR Bundle Archive and Sign")
    print(f"📂 Output directory: {output_dir}")
    print(f"🏷️  Archive name: {archive_name}")
    print(f"📦 Artifacts: {len(existing_artifacts)}")
    print("-" * 60)

    # Create archive
    archive_path = create_archive(existing_artifacts, output_dir, archive_name)

    # Calculate SHA256 hash
    print("\n🔐 Computing SHA256 hash...")
    hash_value = calculate_sha256(archive_path)
    print(f"✅ SHA256: {hash_value}")

    # Save hash to file
    hash_file = Path(str(archive_path) + ".sha256")
    with open(hash_file, "w") as f:
        f.write(f"{hash_value}  {archive_path.name}\n")
    print(f"💾 Hash saved: {hash_file}")

    # Check for private key and sign if present
    signature = None
    private_key_env = os.environ.get("ORCHESTRATOR_PRIVATE_KEY")

    if private_key_env:
        private_key_path = Path(private_key_env)
        if private_key_path.exists():
            print(f"\n🔑 Private key found: {private_key_path}")
            print("✍️  Signing archive...")
            signature = sign_file(archive_path, private_key_path)

            if signature:
                # Save signature to file
                sig_file = Path(str(archive_path) + ".sig")
                with open(sig_file, "w") as f:
                    f.write(signature)
                print(f"✅ Signature saved: {sig_file}")
            else:
                print("⚠️  Signing failed, continuing without signature")
        else:
            print(f"⚠️  Private key path not found: {private_key_path}")
    else:
        print("\n⚠️  ORCHESTRATOR_PRIVATE_KEY not set, skipping signature")

    # Save manifest
    manifest_path = repo_root / "artifacts" / "archive_manifest.json"
    save_manifest(manifest_path, archive_path, hash_value, signature, artifact_paths)

    # Output results to stdout
    print("\n" + "=" * 60)
    print("✅ ARCHIVE COMPLETE")
    print("=" * 60)
    print(f"Archive: {archive_path}")
    print(f"SHA256:  {hash_value}")
    if signature:
        print("Signed:  Yes")
    else:
        print("Signed:  No")
    print(f"Manifest: {manifest_path}")
    print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
