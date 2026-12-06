# popusintes-spice

popusintes-spice is a shared library of SPICE models for simulating the [popusintes](https://github.com/piruetasxyz/popusintes) Eurorack modules by [piruetas](https://piruetas.xyz) in KiCad (ngspice). The models are written from the components' datasheets, and each file explains where every parameter comes from. Licensed under CERN-OHL-P-2.0 (see [LICENSE.md](./LICENSE.md)).

## Modelos

| Archivo | Modelo | Tipo en KiCad (Sim.Device) | Pines | Fuente |
|---|---|---|---|---|
| `tl072.lib` | `TL072_UNO` | SUBCKT | noinv inv vpos vneg salida | TI SLOS080W (julio 2025), TL07xC |
| `tl072.lib` | `TL072_DOBLE` | SUBCKT | salida_a inv_a noinv_a vneg noinv_b inv_b salida_b vpos (orden del SOIC-8) | — |
| `1n5817.lib` | `1N5817` | D | — | 1N5817W de Shandong Jingdao (LCSC C169541) |
| `eurorack.lib` | `FUENTE_EURORACK` | SUBCKT | pines 1 a 10 del header de alimentación | — |
| `eurorack.lib` | `JACK_ENTRADA` | SUBCKT | s tn t; parámetros `amplitud` (V pico) y `frecuencia` | — |
| `eurorack.lib` | `JACK_SALIDA` | SUBCKT | s tn t | — |

- `TL072_UNO`: modelo de comportamiento (fuentes B). Reproduce ganancia, producto ganancia-banda, margen de fase, slew rate, recorte según la alimentación, impedancia de salida y consumo por riel. No modela ruido, offset ni distorsión. Bajo ±2.25 V (fuera del rango de operación del TL072) el consumo está calibrado con una medición de la placa suma rev-a y no con la hoja de datos.
- `1N5817`: curva directa, fuga en inverso a ~10 V y capacidad de juntura ajustadas a las curvas típicas a 25 °C. La fuga no crece con la tensión inversa, como en el diodo real.
- `eurorack.lib`: cada conector se comporta como lo que tiene enchufado (fuente de ±12 V, oscilador senoidal, entrada de 100k de otro módulo), para simular el módulo sin agregar fuentes al esquemático.

## Uso en un módulo

Se agrega como submódulo de git en `terceros/popusintes-spice`:

```sh
git submodule add https://github.com/piruetasxyz/popusintes-spice.git terceros/popusintes-spice
```

En el esquemático, cada símbolo lleva en `Sim.Library` la ruta relativa a la carpeta del proyecto de KiCad, por ejemplo `../../terceros/popusintes-spice/tl072.lib` para un proyecto en `hardware/modulo-v-0-rev-a/`, y en `Sim.Name` el nombre del modelo. Al clonar el módulo hay que traer también los submódulos:

```sh
git clone --recursive https://github.com/piruetasxyz/<modulo>.git
```

Cada módulo queda fijo en un commit de popusintes-spice: si un modelo cambia, las simulaciones de los módulos no cambian hasta actualizar el submódulo (`git submodule update --remote terceros/popusintes-spice`).

## Pruebas

```sh
python3 pruebas/verificar.py
```

Simula cada modelo con la libngspice de KiCad (en macOS la encuentra sola; en otro sistema, pasar su ruta como argumento) y compara las mediciones con las hojas de datos. Hay que correrlo después de cambiar un modelo.

## Módulos que lo usan

- [suma](https://github.com/piruetasxyz/suma): `tl072.lib`, `1n5817.lib`, `eurorack.lib`.
- [atenu](https://github.com/piruetasxyz/atenu): `eurorack.lib`.
