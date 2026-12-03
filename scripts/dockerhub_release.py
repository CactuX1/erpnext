#!/usr/bin/env python3
"""Check a Docker Hub release tag or verify its published manifest."""

import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

NAMESPACE = "cactuxcz"
REPOSITORY = "erpnext"
HUB = "https://hub.docker.com"


def request_json(url, *, token=None, data=None, headers=None):
    request_headers = {"Accept": "application/json", "User-Agent": "cactux-erpnext-release"}
    request_headers.update(headers or {})
    if token:
        request_headers["Authorization"] = f"Bearer {token}"
    if data is not None:
        request_headers["Content-Type"] = "application/json"
        data = json.dumps(data).encode()
    request = urllib.request.Request(url, data=data, headers=request_headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response), dict(response.headers)


def hub_token(username, password):
    data, _ = request_json(
        f"{HUB}/v2/auth/token", data={"identifier": username, "secret": password}
    )
    token = data.get("access_token") or data.get("token")
    if not token:
        raise RuntimeError("Docker Hub did not return an access token")
    return token


def check_available(username, password, tag):
    token = hub_token(username, password)
    repo = f"{HUB}/v2/namespaces/{NAMESPACE}/repositories/{REPOSITORY}"
    # Verify repository access before interpreting a tag 404 as an available tag.
    info, _ = request_json(repo, token=token)
    permissions = info.get("permissions") or {}
    if not (permissions.get("write") or permissions.get("admin")):
        raise RuntimeError("Docker Hub credentials do not have confirmed write access to the repository")
    settings = info.get("immutable_tags_settings") or {}
    rules = settings.get("rules") or []
    try:
        protected = settings.get("enabled") is True and any(re.search(rule, tag) for rule in rules)
    except (TypeError, re.error) as error:
        raise RuntimeError("Could not verify the Docker Hub immutable-tag rules") from error
    if not protected:
        raise RuntimeError("Enable an immutable-tag rule matching the release tag on Docker Hub")
    try:
        request_json(f"{repo}/tags/{urllib.parse.quote(tag, safe='')}", token=token)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            print(f"Docker Hub tag is available: {NAMESPACE}/{REPOSITORY}:{tag}")
            return
        raise
    raise RuntimeError(f"Docker Hub tag already exists: {NAMESPACE}/{REPOSITORY}:{tag}")


def verify_manifest(username, password, tag, expected_digest):
    credentials = base64.b64encode(f"{username}:{password}".encode()).decode()
    query = urllib.parse.urlencode(
        {"service": "registry.docker.io", "scope": f"repository:{NAMESPACE}/{REPOSITORY}:pull"}
    )
    auth, _ = request_json(
        f"https://auth.docker.io/token?{query}", headers={"Authorization": f"Basic {credentials}"}
    )
    token = auth.get("token") or auth.get("access_token")
    if not token:
        raise RuntimeError("Docker registry did not return a pull token")
    headers = {
        "Accept": ", ".join(
            [
                "application/vnd.oci.image.index.v1+json",
                "application/vnd.docker.distribution.manifest.list.v2+json",
            ]
        )
    }
    url = f"https://registry-1.docker.io/v2/{NAMESPACE}/{REPOSITORY}/manifests/{urllib.parse.quote(tag, safe='')}"
    for attempt in range(6):
        try:
            manifest, response_headers = request_json(url, token=token, headers=headers)
            digest = next(
                (value for name, value in response_headers.items() if name.lower() == "docker-content-digest"),
                None,
            )
            if digest != expected_digest:
                raise RuntimeError("Published tag digest does not match the build digest")
            platforms = {
                (entry.get("platform", {}).get("os"), entry.get("platform", {}).get("architecture"))
                for entry in manifest.get("manifests", [])
            }
            required = {("linux", "amd64"), ("linux", "arm64")}
            if not required.issubset(platforms):
                raise RuntimeError("Published manifest is missing linux/amd64 or linux/arm64")
            print(f"Verified {NAMESPACE}/{REPOSITORY}:{tag} digest {digest} (linux/amd64, linux/arm64)")
            return
        except urllib.error.HTTPError as error:
            if error.code != 404 or attempt == 5:
                raise
            time.sleep(5)


def main():
    username = os.environ.get("DOCKERHUB_USERNAME", "")
    password = os.environ.get("DOCKERHUB_TOKEN", "")
    tag = os.environ.get("IMAGE_TAG", "")
    if not username or not password or not tag:
        raise RuntimeError("DOCKERHUB_USERNAME, DOCKERHUB_TOKEN and IMAGE_TAG are required")
    if len(sys.argv) != 2 or sys.argv[1] not in {"check", "verify"}:
        raise RuntimeError("Specify check or verify")
    if sys.argv[1] == "check":
        check_available(username, password, tag)
    else:
        digest = os.environ.get("EXPECTED_DIGEST", "")
        if not digest.startswith("sha256:"):
            raise RuntimeError("A build digest is required for verification")
        verify_manifest(username, password, tag, digest)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, urllib.error.URLError, ValueError, OSError) as error:
        # Do not print response bodies, credentials, or authorization headers.
        print(f"Docker Hub release verification failed: {error}", file=sys.stderr)
        sys.exit(1)
