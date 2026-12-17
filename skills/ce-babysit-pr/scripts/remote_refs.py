"""Read exact GitHub refs through the read-only smart HTTP advertisement."""

import base64
import re
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # In particular, never forward the caller's GitHub credential to another host.
        return None


def advertised_refs(host, owner, repo, refs, token):
    if urlsplit(f"https://{host}/").netloc != host or not re.fullmatch(
        r"[A-Za-z0-9.-]+(?::[0-9]+)?", host
    ):
        raise ValueError("invalid GitHub host")
    path = f"{quote(owner, safe='')}/{quote(repo, safe='')}.git/info/refs"
    request = Request(f"https://{host}/{path}?service=git-upload-pack")
    if token:
        auth = base64.b64encode(f"x-access-token:{token}".encode()).decode()
        request.add_header("Authorization", f"Basic {auth}")
    found = {}
    with build_opener(NoRedirect).open(request, timeout=30) as response:
        if response.headers.get_content_type() != "application/x-git-upload-pack-advertisement":
            raise ValueError("unexpected ref advertisement content type")
        first_packet = True
        while True:
            header = response.read(4)
            if not re.fullmatch(rb"[0-9a-fA-F]{4}", header):
                raise ValueError("invalid or incomplete ref advertisement")
            size = int(header, 16)
            if size == 0:
                if first_packet:
                    first_packet = False
                    continue  # flush separating the service preamble from the ref list
                break
            if size < 4:
                raise ValueError("invalid ref advertisement packet size")
            packet = response.read(size - 4)
            if len(packet) != size - 4:
                raise ValueError("incomplete ref advertisement packet")
            if packet == b"# service=git-upload-pack\n" and first_packet:
                continue
            first_packet = False
            if packet.startswith(b"ERR "):
                raise ValueError("server refused ref advertisement")
            fields = packet.split(b"\0", 1)[0].split()
            if len(fields) != 2:
                continue
            oid, ref = (field.decode("utf-8", errors="replace") for field in fields)
            if ref in refs:
                if ref in found or not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", oid):
                    raise ValueError(f"invalid or duplicate advertised ref {ref}")
                found[ref] = oid
    return found
