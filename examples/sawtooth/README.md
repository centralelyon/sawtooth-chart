# Sawtooth Chart Example

These examples render the same compact sawtooth design from cumulative rows. Each tooth is a fixed cumulative value band, and its horizontal extent is the time needed to reach that band.

## Browser

```sh
../../runDev.sh
```

Open:

```text
http://127.0.0.1:8125/examples/sawtooth/
http://127.0.0.1:8125/examples/sawtooth/vega.html
```

The default page is a D3.js implementation. `vega.html` uses the same `sawtooth()` time-to-value rows as inline data for a Vega specification.

## Notebook

Open `python_notebook.ipynb` from the repository root or from this directory. The notebook imports the local Python package, uses `cumbin`, and renders the same shared-band sawtooth layout as SVG.

## Python

```sh
python3 examples/sawtooth/python_sawtooth.py
```

This writes `examples/sawtooth/sawtooth-python.svg`.
