# Networking (`able.net`)

Connections from the bottom up: TCP, the same encrypted with TLS, HTTP, and
WebSocket. Each example is a whole program; what it prints follows it.

A call that waits (connect, accept, read) holds up only its own task. Errors of
connections are `NetError`s with a `kind` to branch on, such as `TimedOut`,
`ConnectionRefused` or `CertificateNotTrusted`.

## TCP

```able
import able.net.{SocketAddr, TcpListener, TcpStream}
import able.text.string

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

Port 0 takes a free one. `read_chunk(max)` gives what has arrived, at most
`max` bytes, and an empty array at the end. `shutdown(ShutdownWrite)` tells the peer
that nothing more comes, while reading goes on. After
`set_read_timeout(Duration.from_secs(5))!` a read that waits longer fails with
`TimedOut`.

One task may read while another writes. A read that waits ends when the stream is
closed or its task is cancelled.

A connection is an `io.Reader` and an `io.Writer`, as a file is, so everything
that works on bytes works on it. This server answers line by line:

```able
import able.io.{BufferedReader}
import able.net.{SocketAddr, TcpListener, TcpStream}

fn main() -> !void {
  listener := TcpListener.bind(SocketAddr.localhost(0))!
  spawn {
    stream := listener.accept()!
    for line in BufferedReader.wrap(stream).lines() { stream.write_line(`you said ${line}`)! }
    stream.close()
  }

  stream := TcpStream.connect(listener.local_addr())!
  answers := BufferedReader.wrap(stream)
  for word in ["hello", "bye"] {
    stream.write_line(word)!
    print(answers.read_line()!!)
  }
  stream.close()!
}
```

```
you said hello
you said bye
```

In the same way `gzip.reader(stream)` unpacks what comes in,
`JsonReader.of_lines(stream)` reads one JSON value after the other, and
`BufferedWriter.wrap(stream)` collects many small writes; `flush` sends them.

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
import able.text.string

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
that it is still valid, and that it is for this host, but not whether it was
revoked. TLS 1.2 and 1.3 are spoken.
`TlsOptions` has more roots, a certificate of the client, application protocols
(ALPN) and a higher minimum version. Checking less is possible, and called what it is:
`verification: DangerouslyTrustAnyone`. Prefer `extra_roots`. With
`usual_roots: false` those are the only ones trusted.

- `TcpStream` and `TlsStream` both are a `NetStream`: a function that takes one,
  such as `greet` above, works with either.
- `accept` does not wait for the handshake; the first read, write or `session()`
  does, and gives its errors. Handle each connection in a task of its own, and
  set a read timeout so that a client that says nothing does not keep it.
- A connection that breaks off before the peer has ended it is an error
  (`ConnectionAborted`), not the end of the data.
- `TlsStream.upgrade(tcp, host, options)` starts TLS on a connection that is open
  already, as SMTP and PostgreSQL do; `upgrade_server` is the other side of it.
- A key is an unencrypted PKCS#8 one ("BEGIN PRIVATE KEY") for RSA, EC or
  Ed25519, or comes with its certificate from a PKCS#12 file by
  `Identity.from_pkcs12(bytes, password)`.
- `TlsListenerOptions.client_roots` makes a server ask clients for a certificate.

## HTTP

```able
import able.net.{SocketAddr}
import able.net.http.{Client, Response, Router, Server}

fn main() -> !void {
  router := Router.new()
    .get("/greet") { request =>
      name := request.query_param("name") or { "world" }
      Response.json(200, ["hello", name])
    }
    .get("/files/*") { request => Response.text(200, `you asked for ${request.path()}`) }
  server := Server.bind(SocketAddr.localhost(0), router.handler())!
  spawn { server.serve() }

  base := `http://localhost:${server.local_addr().port}`
  client := Client.new()
  print(client.get(`${base}/greet?name=Ann`)!.body_json<Array String>()!)
  print(client.get(`${base}/files/a.txt`)!.body_text()!)
  print(client.get(`${base}/nothing`)!.status)
  server.close()!
}
```

```
[hello, Ann]
you asked for /files/a.txt
404
```

`Response.json` and `body_json` also take types of your own; see
[json](json.md). A response of any status is a `Response`; an `HttpError` means that there was
none. Create one `Client` and share it: it keeps connections open. Time limits
and redirects are in `ClientOptions`, limits for requests in `ServerOptions`. [http](http.md) shows what applications need
besides: parameters, forms, cookies, files, streams.

**HTTPS.** The client speaks it for `https` URLs and checks the server as
`TlsStream.connect` does. A server needs an identity and is otherwise the same:

```able
import able.fs
import able.net.{SocketAddr}
import able.net.http.{Client, ClientOptions, Response, Server}
import able.net.tls.{Certificate, Identity}

fn main() -> !void {
  identity := Identity.from_pem(fs.read_text("server.pem")!, fs.read_text("server.key")!)!
  server := Server.bind_tls(SocketAddr.localhost(0), identity) { _ => Response.text(200, "nobody else can read this") }!
  spawn { server.serve() }

  roots := Certificate.parse_pem(fs.read_text("server.pem")!)!
  client := Client.with_options(ClientOptions { ...ClientOptions.default(), extra_roots: roots })
  print(client.get(`https://localhost:${server.local_addr().port}/`)!.body_text()!)
  server.close()!
}
```

```
nobody else can read this
```

To accept only servers that your own root vouches for, add `usual_roots: false` to the
`ClientOptions`.

`Server.on(listener, handler, options)` serves any `TcpListener` or `TlsListener`, for
example one that asks clients for a certificate.

## WebSocket

A WebSocket carries messages both ways, each a `String` or an `Array u8`. The
handler of an HTTP request returns `WebSocket.accept(request) { socket => ... }`,
and the block then has the connection:

```able
import able.net.{SocketAddr}
import able.net.http.{Router, Server}
import able.net.websocket.{WebSocket}

fn main() -> !void {
  router := Router.new().get("/shout") { request =>
    WebSocket.accept(request) { socket =>
      for message in socket {
        message match {
          case text: String => socket.send(`${text}!`)!,
          case bytes: Array u8 => socket.send(bytes)!
        }
      }
      void
    }
  }
  server := Server.bind(SocketAddr.localhost(0), router.handler())!
  spawn { server.serve() }

  socket := WebSocket.connect(`ws://localhost:${server.local_addr().port}/shout`)!
  socket.send("hello")!
  print(socket.receive()!)
  socket.close()!
  server.close()!
}
```

```
hello!
```

- A `for` loop over the socket ends when either side closes; `receive` then
  fails with an error of kind `Closed`. `close_with(4000, "reason")` says why, and
  `close_reason()` has what the peer said.
- Any task may send. One at a time receives; it also answers the peer when that
  asks whether this side is still there, so let one task receive even if you
  only send.
- After 30 s without a sign of life `receive` asks the peer in turn, and gives up
  after 30 s more. `ping_after` in the options changes that.
- A message of more than 16 MiB ends the connection; see `max_message_bytes`.
- A browser lets every page connect to every server, and sends the cookies of its
  user. `accept` therefore refuses pages of other hosts, unless
  `AcceptOptions.allowed_origins` names them.
- `WebSocketOptions` has headers for the request, subprotocols, and the `tls` settings
  for `wss` URLs.
- Messages are not compressed (`permessage-deflate` is not supported).

## URLs

`Url.parse` takes a URL apart, and `join` follows a link from the page on which
it stands, as a browser does:

```able
import able.net.url.{QueryParam, Url}

fn main() -> !void {
  page := Url.parse("https://tea.example/shop/list?page=2")!
  print(`${page.host} ${page.path} ${page.query_param("page")}`)
  for link in ["mint", "../img/cup.png", "?page=3", "//cdn.example/a.css", "https://able.example"] {
    print(page.join(link)!)
  }
  print(page.with_query_params([QueryParam { name: "find", value: "a & b" }]))
}
```

```
tea.example /shop/list 2
https://tea.example/shop/mint
https://tea.example/img/cup.png
https://tea.example/shop/list?page=3
https://cdn.example/a.css
https://able.example
https://tea.example/shop/list?find=a+%26+b
```

The client takes a `Url` as well as a String: `client.get(page.join(link)!)`.
