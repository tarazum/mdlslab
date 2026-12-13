"""Independent deterministic fixture validator, never called during model inference."""
import re
def solve_table(message):
    lines=message.splitlines()
    if len(lines)!=7 or lines[0]!="Beacon | Badge" or lines[3]!="Badge | Color":
        raise ValueError("bad table header/layout")
    def parse_rows(rows):
        out={}
        for line in rows:
            key,val=line.split(" | ")
            if key in out or not val:
                raise ValueError("bad entry")
            out[key]=val
        return out
    m=re.fullmatch(r"Question: What color is associated with beacon (\w+)\? Choose (\w+) or (\w+)\.",lines[6])
    if not m:
        raise ValueError("bad query")
    target,opt1,opt2=m.groups()
    answer=parse_rows(lines[4:6])[parse_rows(lines[1:3])[target]]
    if answer not in (opt1,opt2):
        raise ValueError("not an offered answer")
    return answer
