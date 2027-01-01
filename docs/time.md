# Time (`able.time`, `able.time.zone`)

| Type | What it is |
|---|---|
| `Duration` | a length of time, to the nanosecond |
| `Instant` | a reading of a clock that only goes forward, to measure with |
| `SystemTime` | a moment: nanoseconds since 1970 in UTC |
| `Date` | a day of the calendar: a birthday, a due date |
| `DateTime` | a date and a time of day: in UTC, or wherever you say it is |
| `TimeZone` | the clocks of a region, or a fixed offset from UTC |
| `ZonedDateTime` | a moment, and what the clocks of a zone show then |

Each example is a whole program; what it prints follows it.

## Measuring and waiting

```able
import able.time
import able.time.{Duration, Instant}

fn main() -> void {
  start := Instant.now()
  time.sleep(Duration.from_millis(20))
  print(start.elapsed() >= Duration.from_millis(20))
  print(Duration.from_secs(90) + Duration.from_millis(500))
  print(Duration.from_mins(90).as_secs())
}
```

```
true
1m30.5s
5400
```

## Dates

`+` and `-` take a `Duration`. `add_days`, `add_months` and `add_years` go by
the calendar; a day that the month does not have becomes its last one.

```able
import able.time.{DateTime, Duration}

fn main() -> !void {
  start := DateTime.date(2028, 1, 31)!.at_time(9, 30)!
  print(start)
  print(start + Duration.from_hours(24))
  print(start.add_months(1))
  print(start.add_years(-1).weekday())
  print(DateTime.date(2027, 2, 29) match { case error: Error => error.message(), case date: DateTime => `${date}` })
}
```

```
2028-01-31T09:30:00Z
2028-02-01T09:30:00Z
2028-02-29T09:30:00Z
7
day 29 is out of range for 2027-02
```

A `Date` has no time of day, so two of them on the same day are equal, and the
distance between them is a number of days:

```able
import able.time.{Date}

fn main() -> !void {
  born := Date.new(1992, 5, 17)!
  due := Date.parse("2026-12-30")!
  print(due.years_since(born))
  print(due - Date.new(2026, 12, 1)!)
  print(due + 2)
  print(due.format("%A, %-d %B"))
  print(due.iso_week())
  for day in due.through(due + 3) { if day.weekday() < 6 { print(day) } }
}
```

```
34
29
2027-01-01
Wednesday, 30 December
2026-W53
2026-12-30
2026-12-31
2027-01-01
```

`Date.today()` is the day it is where the computer is;
`TimeZone.load("Asia/Tokyo")!.now().to_date()` the one in Tokyo. What `+` and
`-` add and take away are days; a `Duration` of hours goes with a `DateTime`.
A week of ISO 8601 belongs to the year of its Thursday, so `iso_week().year` may
differ from the year of the day.

`date_time.to_date()` drops the time, and `date.at_time(9, 30)!` gives one.

## Text

`to_string` and the `parse(text)` of each type use ISO 8601 (RFC 3339). Both `format`
and `parse` take a pattern with the directives of `date(1)`:

| | | | |
|---|---|---|---|
| `%Y` | year | `%H` | hour, 00-23 |
| `%m` | month, 01-12 | `%I` | hour, 01-12 |
| `%B`, `%b` | July, Jul | `%p` | AM or PM |
| `%d` | day, 01-31 | `%M`, `%S` | minute, second |
| `%A`, `%a` | Tuesday, Tue | `%N`, `%3N` | nanoseconds, the first 3 digits |
| `%j` | day of the year | `%z`, `%:z` | +0200, +02:00 |
| `%G`, `%V` | year and number of the ISO week | `%u` | weekday, 1 (Monday) to 7 |
| `%F` | `%Y-%m-%d` | `%Z` | CEST |
| `%T` | `%H:%M:%S` | `%%` | % |

`%-d` leaves out the zero in front, and so do `%-m`, `%-H`, `%-I`, `%-M`,
`%-S`, `%-j` and `%-V`.

```able
import able.time.{DateTime}

fn main() -> !void {
  due := DateTime.parse("14/07/2026 9:05 PM", "%d/%m/%Y %-I:%M %p")!
  print(due)
  print(due.format("%A, %-d %B %Y at %H:%M"))
  print(DateTime.parse("14/7/2026", "%d/%m/%Y") match { case error: Error => error.message(), case date: DateTime => `${date}` })
}
```

```
2026-07-14T21:05:00Z
Tuesday, 14 July 2026 at 21:05
cannot parse "14/7/2026" as "%d/%m/%Y": expected a month at position 4
```

An unknown directive is a mistake in the program and raises. The dates of HTTP
header fields are `http_date` and `parse_http_date` in `able.net.http`.

## Time zones

`zone.at(date)` is the moment at which the clocks of the zone show a date and
time. `moment.in_zone(zone)` shows a moment, which may be a `SystemTime`, a
`DateTime` in UTC or a `ZonedDateTime`, on the clocks of a zone.

```able
import able.time.{DateTime, Duration, SystemTime}
import able.time.zone.{TimeZone, ZonedDateTime}

fn main() -> !void {
  paris := TimeZone.load("Europe/Paris")!
  tokyo := TimeZone.load("Asia/Tokyo")!

  meeting := paris.at(DateTime.date(2026, 7, 14)!.at_time(9, 0)!)
  print(meeting)
  print(meeting.in_zone(tokyo))
  print(meeting.in_zone(tokyo) == meeting)
  print(meeting.format("%a %-d %b, %H:%M %Z"))
  print(meeting.local.hour)
  print(meeting.to_utc())

  print(SystemTime.from_unix_secs(0).in_zone(paris))
  print(ZonedDateTime.parse("2026-07-14T03:00:00-04:00")! == meeting)

  before := paris.at(DateTime.date(2026, 3, 28)!.at_time(14, 0)!)
  print(before.add_days(1))
  print(before + Duration.from_days(1))
}
```

```
2026-07-14T09:00:00+02:00
2026-07-14T16:00:00+09:00
true
Tue 14 Jul, 09:00 CEST
9
2026-07-14T07:00:00Z
1970-01-01T01:00:00+01:00
true
2026-03-29T14:00:00+02:00
2026-03-29T15:00:00+02:00
```

- `TimeZone.load` knows the names of the IANA database (`TimeZone.names()`),
  `TimeZone.local()` is the zone of the computer, `TimeZone.utc()` and
  `TimeZone.fixed(duration)` have the same offset always. Load a zone once and
  keep it.
- Two `ZonedDateTime`s are equal when they are the same moment, and sort by it.
- `add_days(1)` is the same time tomorrow, which can be 23 or 25 hours away;
  `+ Duration.from_days(1)` is always 24 hours.
- In JSON a `ZonedDateTime` is its ISO 8601 text and a `TimeZone` its name.
  The text has the offset but not the region, so what is read back is in a
  fixed zone. Store the name beside it when later arithmetic needs it.
- An abbreviation is that of today, also for old dates, and does not identify a
  zone. Names, abbreviations and what counts as daylight time come from the
  Java runtime. (In Ireland, summer time counts as daylight time there.)

### When the clocks change

A time can be skipped when the clocks go forward, and come twice when they go
back. `at` takes the earlier of two, and moves a skipped time forward by the
length of the gap. `moments` tells:

```able
import able.time.{DateTime}
import able.time.zone.{Once, Skipped, TimeZone, Twice}

fn main() -> !void {
  paris := TimeZone.load("Europe/Paris")!
  for text in ["2026-03-29 02:30", "2026-06-01 02:30", "2026-10-25 02:30"] {
    local := DateTime.parse(text, "%F %H:%M")!
    print(paris.at(local))
    paris.moments(local) match {
      case Once { time } => print(`  once: ${time}`),
      case Twice { earlier, later } => print(`  twice: ${earlier} and ${later}`),
      case Skipped { moved, resumes } => print(`  skipped: ${moved}, or ${resumes} right after the gap`)
    }
  }
}
```

```
2026-03-29T03:30:00+02:00
  skipped: 2026-03-29T03:30:00+02:00, or 2026-03-29T03:00:00+02:00 right after the gap
2026-06-01T02:30:00+02:00
  once: 2026-06-01T02:30:00+02:00
2026-10-25T02:30:00+02:00
  twice: 2026-10-25T02:30:00+02:00 and 2026-10-25T02:30:00+01:00
```
