from socket import *
import sys
import os

# Get IP from command-line or default to localhost
host_ip = sys.argv[1] if len(sys.argv) > 1 else "localhost"

# Create a server socket, bind it to a port and start listening
tcpSerSock = socket(AF_INET, SOCK_STREAM)
tcpSerSock.bind((host_ip, 8888))
tcpSerSock.listen(5)

print(f"Proxy server running on {host_ip}:8888")

while True:
    print('Ready to serve...')
    tcpCliSock, addr = tcpSerSock.accept()
    print('Received a connection from:', addr)

    try:
        message = tcpCliSock.recv(4096).decode()
        if not message or "GET" not in message:
            tcpCliSock.close()
            continue

        print(message)

        # Extract first line of the request
        first_line = message.split('\n')[0]
        url = first_line.split(' ')[1]

        # Ignore favicon.ico
        if url == "/favicon.ico":
            print("Ignoring favicon request")
            tcpCliSock.close()
            continue

        # Remove leading slash
        filename = url.lstrip('/')
        print("Requested file:", filename)

        filetouse = "/" + filename
        fileExist = False

        try:
            f = open(filetouse[1:], "rb")
            outputdata = f.read()
            fileExist = True

            tcpCliSock.send(b"HTTP/1.0 200 OK\r\n")
            tcpCliSock.send(b"Content-Type:text/html\r\n\r\n")
            tcpCliSock.send(outputdata)

            print('Read from cache')

        except IOError:
            print("File not in cache. Fetching from origin server...")
            # Create a socket to connect to the remote web server
            try:
                c = socket(AF_INET, SOCK_STREAM)
                hostn = filename.replace("www.", "", 1).split('/')[0]
                parts = filename.split('/', 1)
                hostn = parts[0]
                path = '/' + parts[1] if len(parts) > 1 else '/'

                print("Connecting to host:", hostn)
                c.connect((hostn, 80))

                request_line = f"GET {path} HTTP/1.0\r\nHost: {hostn}\r\n\r\n"
                c.send(request_line.encode())

                buff = b""
                while True:
                    data = c.recv(4096)
                    if not data:
                        break
                    buff += data

                # Send response to client
                tcpCliSock.sendall(buff)

                # Save to cache
                os.makedirs(os.path.dirname(filetouse[1:]), exist_ok=True)
                with open(filetouse[1:], "wb") as tmpFile:
                    tmpFile.write(buff)

            except Exception as e:
                print("Illegal request:", e)
                tcpCliSock.send(b"HTTP/1.0 404 Not Found\r\n")
                tcpCliSock.send(b"Content-Type:text/html\r\n\r\n")
                tcpCliSock.send(b"<html><body><h1>404 Not Found</h1></body></html>")

    except Exception as e:
        print("Error:", e)

    tcpCliSock.close()
