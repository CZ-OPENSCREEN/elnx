from os import environb
import socket
import logging
import re
import ipaddress as ip
from io import BytesIO
import pycurl
from django.conf import settings
from urllib.parse import urlencode
from typing import Literal, get_args
import json

logger = logging.getLogger(__name__)
# curl-based HTTP client which offers partial protection against SSRF
# (unauthorized access to local resources), see: https://curl.se/libcurl/security.html#Local

# Partial protection means that access to local IP addresses is prohibited, but
# the attacker might still be able to bypass firewalls by using the public IP of the current server
# Simply put:
# * Service listening on 127.0.0.1, or 192.168.1.13 host cannot be accessed
# * Service listening on 0.0.0.0 can be accessed, even when protected by a firewall
#   (doesn't matter if external or internal one)

blocked_networks = list(map(ip.ip_network, [
    # https://en.wikipedia.org/wiki/Reserved_IP_addresses
    "0.0.0.0/8",
    "10.0.0.0/8",
    "100.64.0.0/10",
    "127.0.0.0/8",
    "169.254.0.0/16",
    "172.16.0.0/12",
    "192.0.0.0/24",
    "192.0.2.0/24",
    "192.31.196.0/24",
    "192.52.193.0/24",
    "192.88.99.0/24",
    "192.88.99.2/32",
    "192.168.0.0/16",
    "192.175.48.0/24",
    "198.18.0.0/15",
    "198.51.100.0/24",
    "203.0.113.0/24",
    "224.0.0.0/4",
    "233.252.0.0/24",
    "240.0.0.0/4",
    "255.255.255.255/32",
    "::/128",
    "::1/128",
    "::ffff:0:0/96",
    "::ffff:0:0:0/96",
    "64:ff9b::/96",
    "64:ff9b:1::/48",
    "100::/64",
    "2001::/32",
    "2001:20::/28",
    "2001:db8::/32",
    "2002::/16",
    "3fff::/20",
    "5f00::/16",
    "fc00::/7",
    "fe80::/10",
    "ff00::/8",
]))


def _validate_ip(address: str):
    parsed = ip.ip_address(address)
    return not any(parsed in net for net in blocked_networks)


def _validate_port(port: int):
    if port in {80, 443}:
        return True

    return port > 1024


def _is_explicitly_allowed(address: str, port: int):
    parsed = ip.ip_address(address)
    for (cidr, allowed_ports) in settings.SSRF_SAFE_LOCAL_IPS:
        network = ip.ip_network(cidr)
        if parsed in network and port in allowed_ports:
            return True
    return False


class ConnectionRejected(Exception):
    def __init__(self, message, addr, port) -> None:
        super().__init__(message)
        self.addr = addr
        self.port = port


def _opensocket(curl, purpose, curl_address):
    family, socktype, protocol, address = curl_address
    logger.debug("Validating HTTP connection to '%s'", address)
    if not _validate_ip(address[0]) or not _validate_port(address[1]):
        if not _is_explicitly_allowed(address[0], address[1]):
            curl.exception = ConnectionRejected(
                f"Cannot connect to '{address[0]}:{address[1]}'", address[0], address[1]
            )
            return pycurl.SOCKET_BAD

    s = socket.socket(family, socktype, protocol)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
    return s


allowed_methods = Literal["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"]


def _prepare(
    url, force_tls=True, proxies: dict | None = None,
    params: dict | None = None, headers: dict | None = None,
    method: allowed_methods | None = None,
    params_encode: Literal["urlencode", "multipart", "json"] = "urlencode"
):
    buffer = BytesIO()
    c = pycurl.Curl()
    if force_tls:
        # forcing TLS effectively disallows access to a large fraction of local services,
        # which do not support TLS or use self-signed certificates and the handshake will fail
        # it also makes things like this way less likely:
        #  https://infosecwriteups.com/exploiting-redis-through-ssrf-attack-be625682461b
        url = re.sub("^http:", "https:", url)

    # backwards compatibility from e.g. OLS search (requests)
    # may be omitted later
    if proxies:
        pk = "https" if url.lower().startswith("https") else "http"
        l2k = {k.lower(): k for k in proxies.keys()}
        if pk in l2k:
            pval = proxies.get(l2k[pk])
            if pval:
                c.setopt(pycurl.PROXY, pval)

    if method is not None:
        assert method in get_args(allowed_methods)
        c.setopt(pycurl.CUSTOMREQUEST, method)
    if params:
        if method is None or method == "GET":
            url = f"{url}?{urlencode(params)}"
        else:
            if params_encode == "urlencode":
                c.setopt(c.POSTFIELDS, urlencode(params))
            elif params_encode == "multipart":
                c.setopt(pycurl.HTTPPOST, [(k, v) for k, v in params.items()])
            elif params_encode == "json":
                headers = headers or {}
                headers['Content-Type'] = 'application/json'
                c.setopt(c.POSTFIELDS, json.dumps(params))

    if headers:
        hv = []
        for k, v in headers.items():
            hv.append(f"{k}: {v}")
        c.setopt(pycurl.HTTPHEADER, hv)

    c.setopt(pycurl.URL, url)
    c.setopt(pycurl.WRITEDATA, buffer)
    c.setopt(pycurl.FOLLOWLOCATION, True)
    c.setopt(pycurl.VERBOSE, settings.DEBUG)
    c.setopt(pycurl.FAILONERROR, True)
    c.setopt(pycurl.USERAGENT, "ELNX")
    c.setopt(pycurl.TIMEOUT, getattr(settings, "PROTECTED_HTTP_TIMEOUT", 60))
    c.setopt(pycurl.CONNECTTIMEOUT, getattr(settings, "PROTECTED_HTTP_CONNECT_TIMEOUT", 10))
    c.setopt(pycurl.MAXFILESIZE, getattr(settings, "PROTECTED_HTTP_MAX_SIZE", 200 * 1024**2))
    c.setopt(pycurl.MAXREDIRS, 5)
    c.setopt(pycurl.PROTOCOLS, pycurl.PROTO_HTTPS | (0 if force_tls else pycurl.PROTO_HTTP))

    if (ca_file := environb.get(b"SSL_CERT_FILE")):
        c.setopt(pycurl.CAINFO, ca_file)

    if settings.SSRF_SAFE_PROXY:
        # we are not able to filter connections via proxy,
        # so it's solely the proxy responsibility to filter connections
        # (ideally, the proxy is simply an isolated VPS in a cloud data center)
        c.setopt(pycurl.PROXY, settings.SSRF_SAFE_PROXY)
        c.setopt(pycurl.NOPROXY, "")
    else:
        c.setopt(
            pycurl.OPENSOCKETFUNCTION,
            lambda purpose, address: _opensocket(c, purpose, address)
        )
    c.exception = None

    # TODO: route requests through proxy?

    return buffer, c


def _perform(c):
    try:
        c.perform()
    except pycurl.error as e:
        if c.exception:
            raise c.exception from e
        raise e


def get(url: str, **kwargs) -> bytes:
    buffer, c = _prepare(url, **kwargs)
    try:
        _perform(c)
        return buffer.getvalue()
    finally:
        c.close()
