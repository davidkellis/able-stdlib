# Web applications (`able.net.http`)

[net](net.md) introduces the server and the client. This page is about what an
application needs besides. Each example is a whole program.

## Routes

```able
import able.net.http.{Request, Response, Router}

fn main() -> !void {
  router := Router.new()
    .get("/teas/:id") { request =>
      id := request.param<i64>("id")!
      if id > 100 { return Response.not_found() }
      Response.json(200, ["tea", `${id}`])
    }
    .get("/search") { request =>
      text := request.query_value<String>("q")!
      page := request.query_or("page", 1_i64)!
      Response.text(200, `${text}, page ${page}`)
    }

  for target in ["/teas/7", "/teas/green", "/teas/700", "/search?q=mint", "/search"] {
    response := router.handle(Request.get(target))
    print(`${response.status} ${response.body_text()!}`)
  }
}
```

```
200 ["tea","7"]
400 "id": invalid digit in i64 literal: "green"
404 not found
200 mint, page 1
400 "q" is missing in the query
```

`router.handle` answers one request without a server, which is all that tests
need. For a server write `Server.bind(address, router.handler())!`.

A handler may use `!`. What the client did wrong, such as a parameter that is no
number or JSON that does not fit in `request.body_json<Order>()!`, becomes a 400
with the reason. Every other error becomes a 500 that tells the client nothing,
and goes to `ServerOptions.on_error`, which writes it to the standard error.

`:name` stands for one part of the path. `/files/*` matches everything below
`/files/`, and `param<String>("*")` is the rest. Implement `FromParam` to read
types of your own.

## Around every handler

A layer takes a handler and returns another one:

```able
import able.net.http.{Handler, Request, Response, Router, compressed}

fn logged(handler: Handler) -> Handler {
  { request =>
    response := handler(request)!
    print(`${request.method} ${request.target} ${response.status}`)
    response
  }
}

fn only_admins(handler: Handler) -> Handler {
  { request => if request.cookie("role") == "admin" { handler(request) } else { Response.text(403, "admins only") } }
}

fn main() -> void {
  admin := Router.new().get("/users") { _ => Response.text(200, "Ann") }.use(only_admins)
  app := Router.new()
    .get("/") { _ => Response.html(200, "<h1>Tea</h1>") }
    .mount("/admin", admin)
    .use(logged)
    .use(compressed)

  app.handle(Request.get("/"))
  app.handle(Request.get("/admin/users"))
  app.handle(Request.get("/admin/users").header("Cookie", "role=admin"))
}
```

```
GET / 200
GET /admin/users 403
GET /admin/users 200
```

(A real check looks a random session up; anybody can write `role=admin`.)
`compressed` is part of the library: gzip for the clients that read it.

## Forms and uploads

```able
import able.io.temp
import able.net.http.{Request, Response, Router, Upload}
import able.text.string

fn main() -> !void {
  temp.with_dir { photos =>
    router := Router.new().post("/teas") { request =>
      form := request.form()!
      name := form["name"]!
      grams := form.value_or("grams", 100_i64)!
      if photo := form.upload("photo") { photo.save_as(photos / `${name}.jpg`)! }
      Response.redirect(`/teas/${name}`)
    }

    body := "name=mint&grams=50".bytes().to_array()
    response := router.handle(Request.post("/teas", body, "application/x-www-form-urlencoded"))
    print(`${response.status} ${response.headers.get("Location") or { "" }}`)
    void
  }
}
```

prints `303 /teas/mint`.

A form of many fields is easier to read into a struct. `form_as` does it for the
form in the body, `query_as` for the query:

```able
import able.net.http.{FromForm, Request, Response, Router}

struct Order { tea: String, grams: i64, gift: bool, note: ?String, extras: Array String }
derive FromForm for Order

fn main() -> !void {
  router := Router.new().get("/order") { request =>
    order := request.query_as<Order>()!
    Response.text(200, `${order.grams} g ${order.tea}, gift: ${order.gift}, ${order.extras.len()} extras`)
  }
  for query in ["tea=mint&grams=50&gift=on&extras=cup&extras=spoon", "tea=mint&grams=50&note=", "tea=mint", "tea=mint&grams=few"] {
    response := router.handle(Request.get(`/order?${query}`))
    print(`${response.status} ${response.body_text()!}`)
  }
}
```

```
200 50 g mint, gift: true, 2 extras
200 50 g mint, gift: false, 0 extras
400 "grams" is missing
400 "grams": invalid digit in i64 literal: "few"
```

A `bool` that was not sent is false, since browsers leave out a box that is not
ticked. A `?T` is nil when it was not sent or is empty, and an `Array T` has
everything that was sent under the name. For files use `form.upload`.

`form` reads both kinds of forms that browsers send.
Files go straight to the disk and are removed when the request is answered,
unless `save_as` kept them, so their size does not matter;
`ServerOptions.max_upload_bytes` (100 MiB) limits a form, `max_body_bytes`
(16 MiB) everything else. `photo.filename` and `photo.content_type` are claims
of the client: choose the name yourself. `request.each_part { part => ... }`
hands you each part as a `Reader` while it arrives.

## Cookies

```able
import able.net.http.{Cookie, Response}
import able.time.{Duration}

fn main() -> void {
  response := Response.redirect("/")
    .set_cookie(Cookie { ...Cookie.new("session", "8f3a"), max_age: Duration.from_days(30) })
  print(response.headers.get("Set-Cookie") or { "" })
}
```

```
session=8f3a; Path=/; Max-Age=2592000; HttpOnly; SameSite=Lax
```

`request.cookie("session")` reads it, `response.delete_cookie("session")` removes
it. By default scripts in the page do not see a cookie, and forms of other sites
do not send it.

A cookie is `Secure`, which means that browsers send it only over https, when
the request came over https: the server adds that as it sends the response, so a
test that calls `router.handle` does not see it. `secure: true` and
`secure: false` in the `Cookie` decide it yourself. **Behind a proxy that ends
https**, such as nginx or a load balancer, requests reach the server over http:
write `secure: true` there.

## Files

`router.get("/assets/*", files_in("public"))` serves a directory: nothing beside
it, no file whose name begins with a dot, `index.html` for a directory. A client
gets the part it asks for, and 304 when it has the file already.
`send_file(request, path)` does the same for one file, for example after you
have checked who asks.

## Streams and events

```able
import able.net.{SocketAddr}
import able.net.http.{Client, Response, Router, Server}
import able.time.{Duration}
import able.text.string

fn main() -> !void {
  router := Router.new()
    .get("/squares.csv") { _ =>
      Response.stream("text/csv") { out =>
        for n in 1..3 { out.write_line(`${n},${n * n}`)! }
        void
      }
    }
    .get("/news") { _ =>
      Response.events { events =>
        events.send("tea is ready")!
        events.send("tea is cold")
      }
    }
  server := Server.bind(SocketAddr.localhost(0), router.handler())!
  spawn { server.serve() }

  client := Client.new()
  for path in ["squares.csv", "news"] {
    print(client.get(`http://${server.local_addr()}/${path}`)!.body_text()!.trim_end())
  }
  print(server.shutdown(Duration.from_secs(10))!)
}
```

```
1,1
2,4
3,9
data: tea is ready

data: tea is cold
true
```

A streamed body is never in memory as a whole. If its block fails, the
connection is cut, so that the client does not take the part for the whole. In
the browser, `new EventSource("/news")` receives the events. The block normally
runs a loop that waits for news and ends when `send` fails, because the client
has left.

## Ending

```able
import able.net.{SocketAddr}
import able.net.http.{Response, Server}
import able.os.signals
import able.process.{Command}
import able.time.{Duration}

fn main() -> !void {
  heard := signals.listen()
  server := Server.bind(SocketAddr.localhost(0)) { _ => Response.text(200, "tea") }!
  spawn { server.serve() }

  Command.new("sh", ["-c", "kill -TERM $PPID"]).run()!
  print(heard.receive()!!)
  heard.close()
  print(server.shutdown(Duration.from_secs(10))!)
}
```

`shutdown` takes no new requests, lets those that have begun finish, and cuts
what is left after the limit; it is then false. In a program of yours the line
with `kill` is missing, and Ctrl-C does it.

## The client

```able
import able.std
import able.json.{FromJson, ToJson}
import able.net.{SocketAddr}
import able.net.http.{Client, Response, Router, Server}

struct Tea { name: String, grams: i64 }
derive ToJson, FromJson for Tea

fn main() -> !void {
  stock: HashMap String i64 := HashMap.new()
  router := Router.new()
    .put("/teas") { request =>
      tea := request.body_json<Tea>()!
      is_new := !stock.contains(tea.name)
      stock.set(tea.name, tea.grams)
      Response.json(if is_new { 201 } else { 200 }, tea)
    }
    .delete("/teas/:name") { request =>
      if stock.remove(request.param<String>("name")!) == nil { return Response.not_found() }
      Response.new(204)
    }
  server := Server.bind(SocketAddr.localhost(0), router.handler())!
  spawn { server.serve() }

  teas := `http://${server.local_addr()}/teas`
  client := Client.new()
  kept := client.put_json(teas, Tea { name: "mint", grams: 50 })!
  print(`${kept.status} ${kept.body_json<Tea>()!.grams}`)
  gone := client.delete(`${teas}/mint`)!
  print(`${gone.status}, ${gone.body.len()} bytes`)
  print(client.delete(`${teas}/mint`)!.status)
}
```

```
201 50
204, 0 bytes
404
```

`get`, `post`, `post_json`, `put`, `put_json`, `patch_json` and `delete` take a
String or a `Url`. Every status is a `Response`; only a failure to get one is an
error. `Response.new(204)` is an answer without a body. For header fields and
other methods, `send` a request:
`client.send(Request.json("PUT", url, tea)!.header("If-Match", version))!`.

`ClientOptions` has the time limits (30 s for a request with its redirects and
the whole response), whether redirects are followed, and `keep_cookies` for
servers that log you in with a cookie. Compressed responses arrive unpacked.

A `Response` has its whole body in memory, so a body of more than
`max_body_bytes` (256 MiB, counted after unpacking) is an `HttpError` of kind
`TooLarge`. `stream` reads a body of any size while it arrives:

```able
import able.fs.{File}
import able.io
import able.io.temp
import able.net.{SocketAddr}
import able.net.http.{Client, Request, Response, Router, Server}

fn main() -> !void {
  router := Router.new().get("/teas.txt") { _ =>
    Response.stream("text/plain") { out =>
      for n in 1..100_000 { out.write_line(`tea ${n}`)! }
      void
    }
  }
  server := Server.bind(SocketAddr.localhost(0), router.handler())!
  spawn { server.serve() }

  temp.with_dir { dir =>
    request := Request.get(`http://${server.local_addr()}/teas.txt`)
    Client.new().stream(request) { response, body =>
      file := File.create(dir / "teas.txt")!
      size := do { io.copy(body, file)! } ensure { file.close() or {} }
      print(`${response.status}, ${size} bytes`)
      void
    }
  }
}
```

prints `200, 988895 bytes`.
