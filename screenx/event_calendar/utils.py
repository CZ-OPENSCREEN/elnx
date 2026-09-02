import re


class Text2HTML:

    link_re = re.compile(r"(https?://[a-zA-Z0-9\-\._~:/\?#\[\]@&'\(\)\*\+,;%=]+)", re.IGNORECASE)
    ul = re.compile(r"^(?P<remove>\*)")
    ol = re.compile(r"^(?P<remove>\d+(:?.|\)| )?)")

    blocks = {
        "ul": {"wrap": "li", "test": ul, "tag": "ul"},
        "ol": {"wrap": "li", "test": ol, "tag": "ol"},
        "p": {"wrap": "p", "test": True},
    }

    def __init__(self, text):
        self.text = text

    @staticmethod
    def repl(m):
        lnk = m.group(1)
        return f"<a href='{lnk}'>{lnk}</a>"

    def url_replace(self, text):
        return self.link_re.sub(self.repl, text)

    def start_block(self, block):
        if block is not self.block:
            if self.block:
                ot = self.block.get("tag")
                if ot:
                    self.res.append(f"</{ot}>")
            self.block = block
            nt = block.get("tag")
            if nt:
                self.res.append(f"<{nt}>")

    def process_line(self, line):
        line = self.url_replace(line.strip())
        match = None
        for b in self.blocks.values():
            if isinstance(b["test"], bool):
                block = b
                break
            m = b["test"].match(line)
            if m:
                match = m
                block = b
                break
        self.start_block(block)  # type: ignore[unbound-name]  TODO: remove this file
        if match:
            gd = match.groupdict()
            if "remove" in gd:
                line = match.re.sub("", line)
        w = self.block["wrap"]
        line = f"<{w}>{line}</{w}>"
        self.res.append(line)

    def convert(self):
        self.block = None
        self.res = []
        for line in re.split("\r?\n+\r?", self.text):
            self.process_line(line)
        return "\n".join(self.res)
