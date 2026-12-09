"""Resolve source attachments for cross-workspace snapshots without fetching URLs."""
import base64
import json
import re
import time
from urllib.parse import parse_qs, urlsplit


def expires_at(url):
    """CloudFront custom-policy URLs are short-lived; unknown policies are renewed."""
    try:
        policy = parse_qs(urlsplit(url).query)['Policy'][0]
        decoded = base64.b64decode(policy.translate(str.maketrans('-_~', '+=/')))
        statements = json.loads(decoded)['Statement']
        values = [s['Condition']['DateLessThan']['AWS:EpochTime'] for s in statements]
        return min(values) if values and all(type(x) in (int, float) for x in values) else 0
    except (KeyError, ValueError, TypeError):
        return 0


def needs_refresh(text, source, now=None):
    """Avoid REST reads and description writes while existing signatures are healthy."""
    now = time.time() if now is None else now
    rows = source.get('attachments')
    if not isinstance(rows, list):
        return False
    known = {a.get(k) for a in rows if isinstance(a, dict)
             and a.get('workspace_id') == source.get('workspace_id')
             and a.get('issue_id') == source.get('id')
             for k in ('markdown_url', 'url') if isinstance(a.get(k), str)}
    return any(url in known or (url.partition('?')[0] in known and expires_at(url) <= now + 300)
               for url in re.findall(r'https?://[^\s<>"()]+', text))


def resolve(text, source, now=None):
    """Only replace exact URLs belonging to attachments on this source Issue.

    Keep healthy signatures to avoid recurring description edits. Never synthesize
    a CDN URL, strip its signature, or treat arbitrary task URLs as attachments.
    """
    now = time.time() if now is None else now
    attachments = source.get('attachments')
    if not isinstance(attachments, list):
        return text
    replacements = {}
    for attachment in attachments:
        if not isinstance(attachment, dict):
            continue
        if (attachment.get('workspace_id') != source.get('workspace_id')
                or attachment.get('issue_id') != source.get('id')):
            continue
        attachment_id = attachment.get('id')
        stable, download, original = (attachment.get(k) for k in ('markdown_url', 'download_url', 'url'))
        if not all(isinstance(x, str) and x for x in (attachment_id, stable, download, original)):
            continue
        try:
            parts = urlsplit(download)
            stable_parts = urlsplit(stable)
            if (parts.scheme != 'https' or parts.username or parts.password
                    or parts.fragment or not parts.query or re.search(r'[\s<>"()]', download)
                    or download.partition('?')[0] != original
                    or stable_parts.path != '/api/attachments/' + attachment_id + '/download'
                    or expires_at(download) <= now + 300):
                continue
        except ValueError:
            continue
        replacements[stable] = download
        replacements[original] = download
    if not replacements:
        return text

    def replace(match):
        url = match.group(0)
        if url in replacements:
            return replacements[url]
        original = url.partition('?')[0]
        if original in replacements and expires_at(url) <= now + 300:
            return replacements[original]
        return url

    return re.sub(r'https?://[^\s<>"()]+', replace, text)
