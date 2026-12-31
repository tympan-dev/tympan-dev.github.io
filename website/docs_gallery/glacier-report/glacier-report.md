+++
title = "Skarn Glacier Since 1990"
subtitle = "What the stakes say, and how long the old hut has left"
kit = "editorial"
page = "letter"
numbering = true

[meta]
author = "The Skarn field station"
date = "2026-12-12"

[cite]
flow = "Handbook of Valley Ice, chapter 4: how ice flows under its own weight."
stakes = "Skarn Station, Stake Readings 1990 to 2026, station archive."
+++

# In short {#short}

The front has gone back 677 metres since 1990 @cite:stakes. At the rate we expect, it passes the
old hut in about 2048, as @fig:front shows.

::: callout { title = "What we ask for", role = decision }
Move the hut's stores and records by the summer of 2040. Until then the front stays short of the
hut across our whole 8 in 10 range. From 2041 it does not.
:::

# What the front has done {#front-sec}

::: figure front { src = "figures/glacier.toml", caption = "The front, measured to 2026 and expected to 2060. Drawn from the station's own table." }

The loss is quickening: 100 metres in the first ten years, 187 in the next ten and 209 in the ten
after that. The ranges in @fig:front hold the front in 5 cases of 10 and in 8 of 10.

# How we get from stakes to a forecast {#method}

::: figure survey { src = "figures/survey.toml", caption = "Each year's survey sets the model, and the next year's checks it" }

Ice deforms faster than in step with the load on it @cite:flow. With shear stress τ and a
softness *A* that grows with warmth, the rate is

$$ {#glen}
\dot{\varepsilon} = A\,\tau^{3}, \qquad \tau = \rho\, g\, h \sin\alpha
$$

and the front moves by what the ice brings less what the summer takes:

$$ {#front-law}
\frac{dL}{dt} = \frac{1}{h}\left( \int_{0}^{L} b(x)\, dx - m\, T_{s} \right)
$$

Only the softness *A* in @eq:glen and the melt *m* in @eq:front-law are fitted. The rest is measured:

- On the ice, by hand
  - forty stakes, read each month
  - snow depth at twelve of them
- From the air and the mast
  - the front and the surface height, once a year
  - the summer warmth, every hour

# How far it may be {#ranges}

@tbl:years gives the same forecast as numbers.

::: table years { caption = "Metres from the front of 1990" }

| Year | Expected | 5 in 10 | 8 in 10 |
| ---: | ---: | :---: | :---: |
| 2027 | −707 | −714 to −700 | −720 to −694 |
| 2041 | −1,154 | −1,278 to −1,038 | −1,405 to −932 |
| 2048 | −1,395 | −1,596 to −1,213 | −1,802 to −1,051 |
| 2060 | −1,836 | −2,195 to −1,522 | −2,567 to −1,255 |

:::

The hut stands at −1,400 metres. The front may reach it as early as 2041, and in the mildest cases
not before 2060.
