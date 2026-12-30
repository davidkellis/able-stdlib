# XML (`able.encoding.xml`)

Each example is a whole program.

## Reading

```able
import able.encoding.xml

fn main() -> !void {
  library := xml.parse(`
    <library>
      <book id="7"><title>Tea &amp; mugs</title><price>12.50</price></book>
      <book id="8"><title>Kettles</title></book>
    </library>`)!

  for book in library.children("book") {
    price := book.child("price") match { case error: Error => "no price", case price => price.text() }
    print(`${book["id"]!}: ${book.child("title")!.text()}, ${price}`)
  }
}
```

`parse` gives the outermost `Element`:

| | |
|---|---|
| `element["id"]!` | the value of an attribute; `element.attribute("id")` is nil without it |
| `element.child("title")!` | the first element of that name directly in this one |
| `element.children("book")`, `element.children()` | all of that name, or all |
| `element.descendants("book")` | at any depth |
| `element.text()` | all text in it |
| `element.nodes` | everything in order: each an `Element` or a `String` |

Errors are an `XmlError`, with a line and column when the text is malformed and
otherwise with what is missing: `XML: <book> has no <price>`.

Only UTF-8 is read. A `<!DOCTYPE>` is skipped, and the entities it declares are
errors where they are used: a document can neither make the reader open a file
or an address nor blow itself up. Elements may be nested 512 deep.

## Large files

`XmlReader` holds one piece of the document at a time. `elements` gives those of
one name as small trees:

```able
import able.encoding.xml.{XmlReader}
import able.fs
import able.fs.{File}
import able.io.temp

fn main() -> !void {
  temp.with_dir { dir =>
    fs.write_text(dir / "sales.xml", "<sales><sale amount=\"3\"/><sale amount=\"4\"/></sales>")!
    file := File.open(dir / "sales.xml")!
    do {
      for sale in XmlReader.new(file).elements("sale") { print(sale["amount"]!) }
    } ensure { file.close()! }
    void
  }
}
```

The iterator raises errors. For anything else, `reader.read()` returns the next
start tag (an `Element` without contents), `End`, text, `Comment` or
`Instruction`, and nil at the end; `reader.read_contents(element)` completes a
start tag that was just read.

## Writing

```able
import able.encoding.xml
import able.encoding.xml.{Element}

fn main() -> !void {
  book := Element.new("book").set("id", "7")
    .add(Element.new("title").add("Tea & mugs"))
    .add(Element.new("price").add("12.50"))

  print(xml.encode(book)!)
  print(xml.encode_pretty(book)!)
}
```

```
<book id="7"><title>Tea &amp; mugs</title><price>12.50</price></book>
<book id="7">
  <title>Tea &amp; mugs</title>
  <price>12.50</price>
</book>
```

`XmlWriter` writes a document in pieces, to a file or any other `Writer`:

```able
import able.encoding.xml.{Element, XmlWriter}
import able.io.{Stream}

fn main() -> !void {
  writer := XmlWriter.new(Stream.stdout())
  writer.within(Element.new("squares")) { =>
    for n in 1..3 { writer.write(Element.new("square").add(`${n * n}`))! }
    void
  }
}
```

## Namespaces

A name is `Name.new(local, namespace)`, with a prefix as third argument if you
care how it is written. The writer declares namespaces where they are needed:

```able
import able.encoding.xml
import able.encoding.xml.{Element, Name}

ATOM := "http://www.w3.org/2005/Atom"

fn main() -> !void {
  feed := Element.new(Name.new("feed", ATOM)).add(Element.new(Name.new("title", ATOM)).add("News"))
  text := xml.encode(feed)!
  print(text)

  print(xml.parse(text)!.child("title")!.text())
  print(xml.parse(text)!.child(Name.new("title", ATOM))!.name.namespace)
}
```

When you search, a `String` finds elements of any namespace, and a `Name` those
of its own. Attributes are different, since one without a prefix is in no
namespace: `element["id"]` is never `x:id`, for which you ask with
`element[Name.new("id", namespace)]`.

# Media types (`able.net.mime`)

```able
import able.net.mime

fn main() -> void {
  print(mime.type_of("logo.png"))
  print(mime.content_type("index.html"))
  print(mime.extension_of("image/jpeg") or { "bin" })
}
```

```
image/png
text/html; charset=utf-8
jpg
```
