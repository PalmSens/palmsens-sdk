# Working with Datasets

Data retrieved from Lablink comes back as an [xarray.Dataset][].

Since Lablink Hub uses a different data format than the rest of PyPalmSens, there are no [Measurement][pypalmsens.data.Measurement], [Curve][pypalmsens.data.Curve], [pypalmsens.data.EISData][] objects any more. One measurement is one dataset, and all techniques use the same layout. The advantage is that once you can read one dataset you can read all of them.

The [dataset is a standard xarray object](https://docs.xarray.dev/en/stable/user-guide/data-structures.html), so anything in the xarray, numpy, scipy, pandas or matplotlib ecosystem works on it. The PyPalmSens helpers for peak-finding, baseline correction and `.pssession` files expect the old object model, so they do not work with this data. For equivalent-circuit fitting use [impedance.py](https://impedancepy.readthedocs.io). For baseline correction or peak detection use a package of your choice.

## Dataset

All data is stored in an [xarray.Dataset][]. A dataset has three parts, and they map directly onto the PSTrace data structure:

- Dimensions: The axes, each with a defined length (e.g. the _shape_ of the array)
- Coordinates: Labelled points along those axes (e.g. `time_rel` in seconds, `point` as an index)
- Data variables: Labelled data columns or slices per quantity (e.g. `applied_potential`, `measured_current`, `charge`)

Printing a measurement gives you all of it:

```pycon
>>> # from a reference
>>> ds = await session.get_measurement_data('98b49a79-03c6-4737-a5b1-21f1f418cdaf')
>>> # from a measurement
>>> ds = await measurement.get_data()
>>> ds
<xarray.Dataset> Size: 12MB
Dimensions:               (time_rel: 240000)
Coordinates:
  * time_rel              (time_rel) float64 2MB 0.0 0.0005 ... 120.0 120.0
    point                 (time_rel) int64 2MB 0 1 2 3 ... 239999
Data variables:
    timing_flag           (time_rel) int8 240kB 0 0 0 0 ...
    applied_potential     (time_rel) float64 2MB 0.5 0.5 0.5 0.5 ...
    measured_current      (time_rel) float64 2MB 4.365 4.275 ...
    current_range         (time_rel) float64 2MB 0.01 0.01 ...
    current_reading_flag  (time_rel) int8 240kB 2 2 2 2 ...
    charge                (time_rel) float64 2MB 0.0 0.002183 ...
```

Access the data arrays via the coordinate or variable name:

```pycon
>>> ds["measured_current"]
<xarray.DataArray 'measured_current' (time_rel: 240000)> Size: 2MB
array([4.365278, 4.274573, 4.017577, ..., 3.717695, 4.086258, 4.13161 ],
      shape=(240000,))
Coordinates:
  * time_rel  (time_rel) float64 2MB 0.0 0.0005 0.001 ... 120.0 120.0 120.0
    point     (time_rel) int64 2MB 0 1 2 3 4 ... 239996 239997 239998 239999
Attributes:
    units:                A
    long_name:            measured current at WE1
    ancillary_variables:  current_range current_reading_flag timing_flag
    comment:              for SWV/DPV this is the difference current
```

The values are a plain NumPy array:

```pycon
>>> ds["measured_current"].values
array([4.365278, 4.274573, 4.017577, ..., 3.717695, 4.086258, 4.13161 ],
      shape=(240000,))
```

The `*` marks `time_rel` as a *dimension coordinate*, meaning it is the index for that axis. You can select on it directly:

```pycon
>>> # select points between 30 to 60 seconds
>>> ds.sel(time_rel=slice(30, 60))
<xarray.Dataset> Size: 3MB
Dimensions:               (time_rel: 60001)
Coordinates:
  * time_rel              (time_rel) float64 480kB 30.0 30.0 30.0 ... 60.0 60.0
...

>>> # first 100 points
>>> ds.isel(time_rel=slice(0, 100))
<xarray.Dataset> Size: 5kB
Dimensions:               (time_rel: 100)
Coordinates:
  * time_rel              (time_rel) float64 800B 0.0 0.0005 ... 0.049 0.0495
...

```

## Accessing metadata

Everything that is not measured data, such as method settings, instrument details, IDs, timestamps, is stored in `ds.attrs`. This is a plain dictionary holding arbitrary metadata. This is where PyPalmSens stores measurement metadata, for example:

```pycon
>>> ds.attrs["measurement.name"]
'CA'

>>> ds.attrs["instrument.model"]
'EmStat4LR'

>>> ds.attrs["method.name"]
'Chronoamperometry'

>>> ds.attrs["params.potential_v"]
0.5
```

Method parameters all start with `params.` and are technique dependent. The other keys are shared between methods.

You can access variable-specific metadata, such as the units, from the data array itself.
Xarray will use some of these, if present, to automatically label your plots, for example `'units'` and `'long_name'`. PyPalmSens populates them for every data variable.

```pycon
>>> ds["measured_current"].attrs['units']
'A'

>>> ds["measured_current"].attrs['long_name']
'measured current at WE1'
```

!!! Note

    Attributes that belong to the dataset may be dropped after renaming, slicing or doing numerical operations on a dataset. Set `xr.set_options(keep_attrs=True)` if you need to keep them.

## Saving to netCDF

[netCDF](https://www.unidata.ucar.edu/software/netcdf) is the recommended serialisation format for xarray, and a dataset maps directly onto a netCDF file (or onto a single group within one). Save using [xarray.Dataset.to_netcdf][]:

```pycon
>>> ds.to_netcdf("my_measurement.nc")
```

Use [xarray.load_dataset][] to load the dataset:

```pycon
>>> import xarray as xr
>>> ds = xr.load_dataset("my_measurement.nc")

```

Alternatively, loading with [xarray.open_dataset][] opens the file read-only and lazily. Values are only read when you access them, which is helpful for large datasets:

```pycon
>>> with xr.open_dataset("my_measurement.nc") as ds:
...     print(ds["measured_current"].values[:5])
[4.365278 4.274573 4.017577 4.380395 4.378948]

```

When writing data, note that a few restrictions apply to `.attrs`:

1. `None` is not a valid netCDF attribute value. Attribute fields set to `None` will raise a `TypeError` in [to_netcdf][xarray.Dataset.to_netcdf].
2. `bool` is not a valid netCDF attribute type. Attributes may only be characters, integers or floats, so a `True`/`False` attribute fails with `TypeError: illegal data type for attribute ..., got b1`. PyPalmSens stores flags as `int` (0/1).
3. Nested dicts are not allowed in attributes, so `params` and other attributes must stay flattened. PyPalmSens uses `.` as a pseudo-nesting.

## Plotting

You can use the dataset to create a quick plot. For a CA measurement, `time_rel` is the dimension coordinate, so it is used as the x axis automatically:

```pycon
>>> ds["measured_current"].plot()
```

To control the axes, or to plot several quantities together, use [matplotlib](https://matplotlib.org/):

```pycon
>>> import matplotlib.pyplot as plt
>>> fig, ax = plt.subplots()
>>> ax.plot(ds["time_rel"], ds["measured_current"] * 1e6)
>>> ax.set_xlabel("Time (s)")
>>> ax.set_ylabel("Current (µA)")
```

Xarray's line plots expect the x values to be a dimension coordinate. In a CV the applied potential goes up and comes back down, so it cannot serve as an index. Plot one scan from the tree as a scatter plot of the potential against current:

```pycon
>>> scan = tree["scan_0"].dataset
>>> scan.plot.scatter(x="applied_potential", y="measured_current")
```

## DataTree

For techniques that produce a single trace (CA, DPV, NPV, SWV), PyPalmSens returns a `Dataset`.

Some techniques, like CV, can contain several scans. They do not share a `time_rel` axis or a single sweep direction, so the length of each scan is not guaranteed to be the same.

For CV, Lablink returns a [xarray.DataTree][]. A `DataTree` is a [hierarchy of datasets](https://docs.xarray.dev/en/stable/user-guide/hierarchical-data.html), with one `Dataset` per scan:

```pycon
>>> method = ps.CyclicVoltammetry(n_scans=3)
>>> async with instrument.claim() as claim:
...     job = await claim.start_measurement(method)
...     measurement = await job

>>> tree = await measurement.get_data()
>>> tree
<xarray.DataTree>
Group: /
│   Attributes: (12/61)
│       dataset.id: 823e62e6-...
│       ...
├── Group: /scan_0
│       Dimensions: (time_rel: 20)
│       Data variables: applied_potential, measured_current, ...
├── Group: /scan_1
│       Dimensions: (time_rel: 20)
│       Data variables: applied_potential, measured_current, ...
└── Group: /scan_2
        Dimensions: (time_rel: 21)
        Data variables: applied_potential, measured_current, ...
```

Working with the tree:

```pycon
>>> tree.groups                 # all group paths
('/', '/scan_0', '/scan_1', '/scan_2')

>>> tree["scan_0"]              # DataTree node
>>> tree["scan_0"].dataset      # Dataset for this scan
>>> tree["scan_0"].attrs        # attributes for this scan

>>> for name, node in tree.children.items():
...     print(name, dict(node.sizes))
scan_0 {'point': 20}
scan_1 {'point': 20}
scan_2 {'point': 21}

```

Most [Dataset][xarray.Dataset] operations exist on a [DataTree][xarray.DataTree] and are applied to every node, for example: [DataTree.isel][xarray.DataTree], [DataTree.mean][xarray.DataTree], [DataTree.load][xarray.DataTree]. To work with a single scan, select it first and then use it as a dataset.

Saving keeps the hierarchy, because a netCDF file is a set of groups. Use [DataTree.to_netcdf][xarray.DataTree.to_netcdf] for hierarchical data:

```pycon
>>> tree.to_netcdf("cv_tree.nc")
>>> tree = xr.open_datatree("cv_tree.nc")
```

You can also open one group of that file as an ordinary dataset, which is useful if you only need a single scan:

```pycon
>>> ds = xr.open_dataset("cv_tree.nc", group="/scan_0")
```
