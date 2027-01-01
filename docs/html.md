# HTML and templates (`able.text.html`, `able.text.template`)

Each example is a whole program; what it prints follows it.

## Text in HTML

```able
import able.text.html

fn main() -> void {
  print(html.escape("<b>Fish & \"Chips\"</b>"))
  print(html.unescape("caf&eacute; &lt;&#x1F41F;&gt; &copy 2026"))
}
```

```
&lt;b&gt;Fish &amp; &quot;Chips&quot;&lt;/b&gt;
café <🐟> © 2026
```

`escape` is for text between tags and in an attribute with quotes, nowhere
else. For a whole page use a template, which knows the place of each value.

## Templates

```able
import able.json.{JsonObject}
import able.text.template.{Template}

fn main() -> !void {
  page := Template.html("<h1>{{ title }}</h1>
{{ for item, index in items -}}
  <a href=\"{{ item.link }}\">{{ index }}: {{ item.name }}</a>{{ if item.new }} (new){{ end }}
{{ else -}}
  <p>Nothing yet.</p>
{{ end -}}
")!

  items := [
    JsonObject.new().with("name", "Fish & Chips").with("link", "/fish?size=1&sauce=2").with("new", true),
    JsonObject.new().with("name", "<Soup>").with("link", "javascript:alert(1)").with("new", false)
  ]
  print(page.render(JsonObject.new().with("title", "Menu").with("items", items))!)
}
```

```
<h1>Menu</h1>
<a href="/fish?size=1&amp;sauce=2">0: Fish &amp; Chips</a> (new)
<a href="about:invalid">1: &lt;Soup&gt;</a>

```

The data is anything with `ToJson`: your own structs, or a `JsonObject` made on
the spot. `Template.text` makes plain text, such as a mail, and escapes nothing.

| Tag | |
|---|---|
| `{{ user.name }}`, `{{ list.0 }}` | a field, an element |
| `{{ this }}`, `{{ this.end }}` | the data itself; its field with the name of a keyword |
| `{{ price \| money }}` | a filter |
| `{{ if a && !b }}`, `{{ elsif n >= 3 }}`, `{{ else }}`, `{{ end }}` | also `\|\|`, `==`, `!=`, `<`, `<=`, `>` and `( )` |
| `{{ for item in items }}`, `{{ else }}`, `{{ end }}` | `else` is for when there are no items |
| `{{ for item, index in items }}` | `index` from 0; for an object `value, key` |
| `{{ include "row" }}`, `{{ include "row" with item }}` | another template |
| `{{ # a comment }}` | |
| `{{- name -}}` | removes the white space on that side |

- `null` is written as nothing. A field that does not exist is an error, except
  in a condition: `{{ if user.nick }}`, `{{ user.nick || "anonymous" }}`.
- Only `null` and `false` are false, as in Able: 0, "" and an empty array are
  true. Write `{{ if name != "" }}`, and `else` in a loop.
- `==` is false for values of different types; `<` between them is an error.
- An included template sees the data, or what is after `with`, but no loop
  variables.
- There are no calculations. Do them before, or in a filter.

A mistake in the template is an error of `Template.html`, with its place:

```able
import able.text.template.{Template}

fn main() -> void {
  for source in ["<p>{{ if name }}</p>", "<p class={{ name }}>", "<script>greet('{{ name }}')</script>"] {
    Template.html(source) match {
      case error: Error => print(error.message()),
      case _ => print("fine")
    }
  }
}
```

```
template line 1, column 4: this {{ if }} has no {{ end }}
template line 1, column 10: the value of the attribute class needs quotes
template line 1, column 16: a value in a script must be JSON: {{ value | json }}
```

## Several templates, and filters

```able
import able.json.{JsonObject}
import able.text.html.{Html}
import able.text.template.{Templates}
import able.text.string

fn main() -> !void {
  pages := Templates.html()
  pages.filter("euros") { cents: i64 => `€${cents // 100}` }
  pages.html_filter("stars") { count: i64 => Html.trusted(`<b>${"*".repeat(count)}</b>`) }

  pages.add("dish", "<li>{{ name }} {{ price | euros }} {{ rating | stars }}")!
  menu := pages.add("menu", "<ul>{{ for dish in dishes }}{{ include \"dish\" with dish }}{{ end }}</ul>")!
  layout := pages.add("layout", "<title>{{ title }}</title>{{ body }}")!

  data := JsonObject.new().with("title", "Menu").with("dishes", [
    JsonObject.new().with("name", "Soup").with("price", 700).with("rating", 3)
  ])
  body := menu.render_html(data)!
  print(layout.with_html("body", body).render(data)!)
}
```

```
<title>Menu</title><ul><li>Soup €7 <b>***</b></ul>
```

- A filter is a function of one value, of any type with `FromJson`. Register
  filters before the templates that use them; `json` is built in.
- A template can include those added before it, and itself.
- `Html` is markup that is inserted as it is. Only `Html.trusted(text)` makes it
  of text, so those calls are what to check for safety. It cannot be a field of
  the data, since JSON has only strings; it comes from an `html_filter` or from
  `with_html`.
- Set everything up once, when the program starts. Templates do not change
  after that, so any number of tasks can use them.
- `Response.html(200, page.render(data)!)` of `able.net.http` sends a page.

## Where a value may stand

An HTML template follows the HTML around its values, writes each as its place
needs, and refuses the places where no writing would be safe.

| Place | What is written |
|---|---|
| between tags, in `<title>` and `<textarea>` | escaped |
| in an attribute with quotes | escaped |
| at the start of an address: `href`, `src`, `action` and such | as it is when it is relative or begins with `http:`, `https:`, `mailto:`, `tel:`, `sms:`, `ftp:` or `data:image/` (not SVG); otherwise `about:invalid` |
| later in an address: `/users/{{ id }}?tab={{ tab }}` | percent-encoded, `/` too |
| in a script: `const data = {{ data \| json }};` | JSON, with `<`, `>` and `&` as `\u003c` and so on. In JavaScript it must come before the first quote and `/`; in a `<script type="application/json">` it may stand anywhere outside a string |

Refused are values without quotes in an attribute, in the name of a tag or an
attribute, in a comment, in `style`, `on...` and `srcdoc` attributes, in
`<style>`, and as the whole address of a `<script>`, `<object>`, `<embed>` or
`<base>`. To give a value to a script, use JSON or a `data-` attribute.

- The branches of an `if` and the body of a `for` must end where they began or
  at the same kind of place: a tag cannot be opened in one and closed in another.
  Each template begins and ends between tags.
- Attributes that a JavaScript library runs as code, such as `x-on:click` or
  `v-html`, look like any other: do not put values there.
