"""Decode the text/HTML body of an .eml file (handles Base64, quoted-printable, multipart).

Usage: python3 decode_eml.py sample.eml > decoded.txt
Attachments are listed on stderr but never decoded or written to disk.
"""
import sys
from email import policy
from email.parser import BytesParser

if len(sys.argv) != 2:
    sys.exit("Usage: python3 decode_eml.py <file.eml>")

with open(sys.argv[1], 'rb') as f:
    msg = BytesParser(policy=policy.default).parse(f)

for part in msg.walk():
    ctype = part.get_content_type()
    fname = part.get_filename()
    if fname:
        print(f"[ATTACHMENT] {fname} ({ctype}) - not decoded", file=sys.stderr)
    elif part.get_content_maintype() == 'text':
        print(part.get_content())
