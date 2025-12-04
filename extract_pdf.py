import re
import zlib

def extract_text_from_pdf(pdf_path):
    with open(pdf_path, 'rb') as f:
        content = f.read()

    # Find all streams
    # PDF streams look like: << ... /Filter /FlateDecode ... >> stream ... endstream
    # We'll just look for 'stream\r\n' or 'stream\n' and 'endstream'
    
    # Simple regex to find streams. Note: this is a heuristic and might not work for all PDFs.
    # We are looking for the binary data between 'stream' and 'endstream'
    
    # We'll iterate through the file finding 'stream' markers
    text_content = []
    
    start_pointer = 0
    while True:
        start_stream = content.find(b'stream', start_pointer)
        if start_stream == -1:
            break
            
        # Move past 'stream' and newline
        # usually stream\r\n or stream\n
        data_start = start_stream + 6
        if content[data_start] == 0x0d: # \r
            data_start += 1
        if content[data_start] == 0x0a: # \n
            data_start += 1
            
        end_stream = content.find(b'endstream', data_start)
        if end_stream == -1:
            break
            
        stream_data = content[data_start:end_stream]
        
        try:
            # Try to decompress
            decompressed = zlib.decompress(stream_data)
            # Try to decode as utf-8 or latin-1
            try:
                text = decompressed.decode('utf-8')
            except:
                text = decompressed.decode('latin-1', errors='ignore')
                
            # Extract text within parentheses (...) or TJ operators
            # This is very basic PDF text extraction
            # Look for (text)Tj or (text)TJ or [(text)]TJ
            
            # Remove PDF commands, keep text in ()
            # Regex for strings in parens: \((.*?)\)
            # We need to handle escaped parens if possible, but let's keep it simple
            
            strings = re.findall(r'\((.*?)\)', text)
            if strings:
                text_content.extend(strings)
            
            # Also handle TJ arrays: [(str) 20 (ing)] TJ
            # We can just grab everything in parens
            
        except Exception as e:
            # Not a zlib stream or other error
            pass
            
        start_pointer = end_stream + 9

    return "\n".join(text_content)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        print(extract_text_from_pdf(sys.argv[1]))
