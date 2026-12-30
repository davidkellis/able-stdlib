# Networking (`able.net`)

Connections from the bottom up: TCP, the same encrypted with TLS, HTTP, and
WebSocket. Each example is a whole program; what it prints follows it.

A call that waits (connect, accept, read) holds up only its own task. Errors of
connections are `NetError`s with a `kind` to branch on, such as `TimedOut`,
`ConnectionRefused` or `CertificateNotTrusted`.

## TCP

```able
import able.net.{SocketAddr, TcpListener, TcpStream}

fn main() -> !void {
  listener := TcpListener.bind(SocketAddr.localhost(0))!
  spawn {
    loop {
      stream := listener.accept()!
      spawn {
        stream.write_string("hello from the server\n")!
        stream.close()
      }
    }
  }

  stream := TcpStream.connect_host("localhost", listener.local_addr().port, nil)!
  print(stream.read_to_string()!.trim_end())
  stream.close()!
}
```

```
hello from the server
```

Port 0 takes a free one. `read(max)` gives what has arrived, at most `max`
bytes, and an empty array at the end. `shutdown(ShutdownWrite)` tells the peer
that nothing more comes, while reading goes on. After
`set_read_timeout(Duration.from_secs(5))!` a read that waits longer fails with
`TimedOut`.

One task may read while another writes. A read that waits ends when the stream is
closed or its task is cancelled.

## TLS

`able.net.tls` has the same two under other names. A server needs a certificate
and its key. For trying things out, this makes a pair that vouches for itself:

```sh
openssl req -x509 -newkey rsa:2048 -nodes -keyout server.key -out server.pem \
  -days 365 -subj /CN=localhost -addext subjectAltName=DNS:localhost
```

```able
import able.fs
import able.net.{NetError, NetStream, CertificateNotTrusted, SocketAddr}
import able.net.tls.{Certificate, Identity, TlsListener, TlsOptions, TlsStream}

fn greet(stream: NetStream) -> !void {
  stream.write_string("hello, encrypted\n")!
  stream.close()
}

fn main() -> !void {
  identity := Identity.from_pem(fs.read_text("server.pem")!, fs.read_text("server.key")!)!
  listener := TlsListener.bind(SocketAddr.localhost(0), identity)!
  spawn {
    loop {
      stream := listener.accept()!
      spawn { greet(stream) }
    }
  }
  port := listener.local_addr().port

  ## Nobody that is known vouches for the certificate.
  TlsStream.connect("localhost", port) match {
    case error: NetError => if error.kind == CertificateNotTrusted { print(error.message) } else { return error },
    case _ => {}
  }

  roots := Certificate.parse_pem(fs.read_text("server.pem")!)!
  options := TlsOptions { ...TlsOptions.default(), extra_roots: roots }
  stream := TlsStream.connect_with("localhost", port, options)!
  print(stream.read_to_string()!.trim_end())
  print(stream.session()!.peer_certificates[0]!.names)
  stream.close()!
}
```

```
the certificate of localhost is not trusted: no trusted root vouches for it
hello, encrypted
[localhost]
```

`TlsStream.connect(host, port)` is all that a server on the internet needs. It
checks that a root which the Java runtime trusts vouches for the certificate,
that it is still valid, and that it is for this host. TLS 1.2 and 1.3 are spoken.
`TlsOptions` has more roots, a certificate of the client, application protocols
(ALPN) and a higher minimum version. Checking less is possible, and called what it is:
`verification: DangerouslyTrustAnyone`. Prefer `extra_roots`.

- `TcpStream` and `TlsStream` both are a `NetStream`: a function that takes one,
  such as `greet` above, works with either.
- `accept` does not wait for the handshake; the first read, write or `session()`
  does, and gives its errors. Handle each connection in a task of its own, and
  set a read timeout so that a client that says nothing does not keep it.
- A connection that breaks off before the peer has ended it is an error
  (`ConnectionAborted`), not the end of the data.
- `TlsStream.upgrade(tcp, host, options)` starts TLS on a connection that is open
  already, as SMTP and PostgreSQL do.
- A key is an unencrypted PKCS#8 one ("BEGIN PRIVATE KEY") for RSA, EC or
  Ed25519, or comes with its certificate from a PKCS#12 file by
  `Identity.from_pkcs12(bytes, password)`.
- `TlsListenerOptions.client_roots` makes a server ask clients for a certificate.
