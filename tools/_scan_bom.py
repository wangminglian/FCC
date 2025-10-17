import re
b=open('ui_dump.html','rb').read()
print('len', len(b))
BOM=b'\xef\xbb\xbf'
idxs=[m.start() for m in re.finditer(re.escape(BOM),b)]
print('BOM idxs', idxs[:10])
start=b.find(b'<script>\r\n(function()')
print('app script start', start)
if start!=-1:
    end=b.find(b'</script>', start)
    seg=b[start:end]
    inner_idxs=[i for i in idxs if start<=i<end]
    print('BOM inside script count', len(inner_idxs), inner_idxs)