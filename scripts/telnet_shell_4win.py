#!/usr/bin/env python3
"""Minimal scripted telnet client for the modem's login-less /bin/sh (telnetd -l /bin/sh).
Usage: python -I telnet_exec.py <host> <cmdfile>
Reads newline-separated commands from <cmdfile>, runs them over telnet (port 23),
prints the shell output. READ-ONLY use only — never put mtd-raw reads in the cmdfile.
"""
import socket, sys, time

IAC=0xff; DONT=0xfe; DO=0xfd; WONT=0xfc; WILL=0xfb; SB=0xfa; SE=0xf0

def process(data, sock):
    out=bytearray(); resp=bytearray(); i=0; n=len(data)
    while i < n:
        b=data[i]
        if b==IAC and i+1 < n:
            cmd=data[i+1]
            if cmd in (DO,DONT,WILL,WONT) and i+2 < n:
                opt=data[i+2]
                if cmd==DO:   resp += bytes([IAC,WONT,opt])
                elif cmd==WILL: resp += bytes([IAC,DONT,opt])
                i+=3; continue
            if cmd==SB:
                j=i+2
                while j+1 < n and not (data[j]==IAC and data[j+1]==SE): j+=1
                i=j+2; continue
            if cmd==IAC:
                out.append(IAC); i+=2; continue
            i+=2; continue
        out.append(b); i+=1
    if resp:
        try: sock.sendall(bytes(resp))
        except OSError: pass
    return bytes(out)

def main():
    host=sys.argv[1]; cmdfile=sys.argv[2]
    cmds=[l.rstrip('\n') for l in open(cmdfile, encoding='utf-8') if l.strip()]
    s=socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(8)
    s.connect((host,23))
    time.sleep(0.5)
    # drain banner + negotiation
    s.settimeout(1.5); buf=bytearray()
    try:
        while True:
            d=s.recv(4096)
            if not d: break
            buf += process(d, s)
    except socket.timeout:
        pass
    for c in cmds:
        s.sendall((c+'\n').encode()); time.sleep(0.15)
    # sentinel via printf-split so the ECHOED command line does not contain it,
    # only its OUTPUT does (avoids stopping early on the PTY echo).
    s.sendall(b"printf '__DO%s__\\n' NE\n")
    s.settimeout(12); start=time.time()
    try:
        while time.time()-start < 40:
            d=s.recv(4096)
            if not d: break
            buf += process(d, s)
            if b'__DONE__' in bytes(buf): break
    except socket.timeout:
        pass
    s.close()
    text = bytes(buf).decode('utf-8','replace')
    outpath = sys.argv[3] if len(sys.argv) > 3 else cmdfile + '.out'
    with open(outpath, 'w', encoding='utf-8') as f:
        f.write(text)
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    print("WROTE %d chars -> %s" % (len(text), outpath))

if __name__=='__main__':
    main()
