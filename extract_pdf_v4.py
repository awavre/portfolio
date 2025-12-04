import zlib
import re
import sys

def extract_tounicode(pdf_path):
    with open(pdf_path, 'rb') as f:
        content = f.read()

    cursor = 0
    tounicode_maps = []
    content_streams = []

    while True:
        start = content.find(b'stream', cursor)
        if start == -1:
            break
        
        start_data = start + 6
        if start_data < len(content) and content[start_data] == 0x0d:
            start_data += 1
        if start_data < len(content) and content[start_data] == 0x0a:
            start_data += 1
            
        end = content.find(b'endstream', start_data)
        if end == -1:
            break
            
        stream_data = content[start_data:end]
        
        try:
            decompressed = zlib.decompress(stream_data)
            if b'beginbfchar' in decompressed or b'beginbfrange' in decompressed:
                tounicode_maps.append(decompressed)
            else:
                content_streams.append(decompressed)
        except:
            pass
            
        cursor = end + 9
        
    mappings = {}
    for cmap in tounicode_maps:
        cmap_text = cmap.decode('latin-1', errors='ignore')
        for m in re.finditer(r'<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>', cmap_text):
            cid = int(m.group(1), 16)
            uni = int(m.group(2), 16)
            mappings[cid] = chr(uni)
        for m in re.finditer(r'<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>', cmap_text):
            start = int(m.group(1), 16)
            end = int(m.group(2), 16)
            start_uni = int(m.group(3), 16)
            for i in range(start, end + 1):
                mappings[i] = chr(start_uni + (i - start))

    full_text = []
    
    for stream in content_streams:
        decoded_stream = stream.decode('latin-1', errors='ignore')
        
        # Find hex strings <...>
        # We want to capture the whole <...> block
        hex_strings = re.findall(r'<([0-9a-fA-F]+)>', decoded_stream)
        for h in hex_strings:
            if len(h) % 4 == 0:
                chunk = ""
                for i in range(0, len(h), 4):
                    cid = int(h[i:i+4], 16)
                    if cid in mappings:
                        chunk += mappings[cid]
                    else:
                        chunk += f"[{cid:04X}]"
                if len(chunk) > 0:
                    full_text.append(chunk)
        
        # Also look for (...) strings
        # Some PDFs use (...) for text even with Identity-H if the font allows it
        # or if it's simple text.
        parens = re.findall(r'\((.*?)\)', decoded_stream)
        for p in parens:
             # Filter out obvious non-text (like font names)
             if len(p) > 3 and not p.startswith('Mac') and not p.startswith('Win'):
                 full_text.append(f"({p})")

    print("\n".join(full_text))

if __name__ == "__main__":
    if len(sys.argv) > 1:
        extract_tounicode(sys.argv[1])
