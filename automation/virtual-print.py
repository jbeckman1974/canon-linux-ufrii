from pathlib import Path
import socket
import subprocess
import sys
import time

def run(*command):
    return subprocess.check_output(command,text=True).strip()

pdf=Path('/tmp/ufrii-colour.pdf')
ps=b'%!PS-Adobe-3.0\n1 0 0 setrgbcolor 100 100 200 200 rectfill\n0 0 1 setrgbcolor 100 330 160 80 rectfill\nshowpage\n'
subprocess.run(['gs','-q','-dNOPAUSE','-dBATCH','-sDEVICE=pdfwrite','-sOutputFile='+str(pdf),'-'],input=ps,check=True)
for mode in sys.argv[1:]:
    with socket.socket() as receiver:
        receiver.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        receiver.bind(('127.0.0.1',19100))
        receiver.listen()
        receiver.settimeout(45)
        request=run('lp','-d','CanonVM','-o','CNColorMode='+mode,str(pdf))
        print(request,flush=True)
        conn,_=receiver.accept()
        data=bytearray()
        with conn:
            conn.settimeout(20)
            while True:
                part=conn.recv(65536)
                if not part:
                    break
                data.extend(part)
        if len(data)<1000:
            sys.exit('Too little printer output')
        print(mode,len(data),'bytes',flush=True)
    for attempt in range(30):
        if not run('lpstat','-W','not-completed','-o','CanonVM'):
            break
        time.sleep(1)
    else:
        sys.exit('Spooler did not complete the job')
