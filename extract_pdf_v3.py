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
            # Check if it's a ToUnicode map
            if b'beginbfchar' in decompressed or b'beginbfrange' in decompressed:
                tounicode_maps.append(decompressed)
            else:
                content_streams.append(decompressed)
        except:
            pass
            
        cursor = end + 9
        
    print(f"Found {len(tounicode_maps)} ToUnicode maps.")
    
    # Parse maps
    mappings = {}
    for cmap in tounicode_maps:
        cmap_text = cmap.decode('latin-1', errors='ignore')
        print("--- CMap ---")
        print(cmap_text)
        
        # Parse bfchar
        # <0001> <0041>
        for m in re.finditer(r'<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>', cmap_text):
            cid = int(m.group(1), 16)
            uni = int(m.group(2), 16)
            mappings[cid] = chr(uni)
            
        # Parse bfrange
        # <0001> <0005> <0041> (maps 1->A, 2->B, etc.)
        for m in re.finditer(r'<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>', cmap_text):
            start = int(m.group(1), 16)
            end = int(m.group(2), 16)
            start_uni = int(m.group(3), 16)
            for i in range(start, end + 1):
                mappings[i] = chr(start_uni + (i - start))
                
        # Parse bfrange with array
        # <0001> <0002> [<0041> <0042>]
        # This is harder to regex, skipping for now.

    print(f"Parsed {len(mappings)} mappings.")
    
    # Now try to decode content streams
    # Content streams usually have text in () or <>
    # (text)Tj -> text is bytes, we map each byte (or pair of bytes) to unicode
    # <hex>Tj -> hex is bytes
    
    # We need to know if it's 1-byte or 2-byte encoding.
    # Identity-H is usually 2-byte (CID).
    
    full_text = []
    
    for stream in content_streams:
        # Look for text operators
        # (string) Tj
        # (string) ' 
        # (string) "
        # [(str) (ing)] TJ
        
        # We'll just look for (...) and <...>
        
        # Heuristic: if we see <...>, treat as hex string
        # if we see (...), treat as bytes
        
        decoded_stream = stream.decode('latin-1', errors='ignore')
        
        # Find hex strings <...>
        hex_strings = re.findall(r'<([0-9a-fA-F]+)>', decoded_stream)
        for h in hex_strings:
            # Try to decode as sequence of 2-byte CIDs
            if len(h) % 4 == 0:
                # 2-byte CIDs
                chunk = ""
                for i in range(0, len(h), 4):
                    cid = int(h[i:i+4], 16)
                    if cid in mappings:
                        chunk += mappings[cid]
                    else:
                        chunk += "?"
                if len(chunk) > 1: # Filter noise
                    full_text.append(chunk)
                    
        # Find parens strings (...)
        # Note: parens can contain escaped chars.
        # We'll assume basic parens for now.
        # Identity-H usually uses <hex> for CIDs, but sometimes (...)
        
    print("--- Extracted Text ---")
    print("\n".join(full_text))

if __name__ == "__main__":
    if len(sys.argv) > 1:
        extract_tounicode(sys.argv[1])
