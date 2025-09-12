import sys, unicodedata, re
data = sys.stdin.buffer.read()
text = data.decode("utf-8", errors="replace")
for k,v in { "â€˜":"'", "â€™":"'", "â€œ":'"'", "â€":'"'", "â€“":"-", "â€”":"-", "â€¦":"...", "Â ":" " }.items():
    text = text.replace(k, v)
text = re.sub(r"[í €-í¿¿]", "", text)
text = "".join(ch for ch in text if ord(ch) <= 0xFFFF)
text = unicodedata.normalize("NFC", text)
sys.stdout.write(text)
