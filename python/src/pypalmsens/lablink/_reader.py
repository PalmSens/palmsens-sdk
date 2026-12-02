

def read(client, technique_id, raw_datasets):

    datasets = []

    for raw_dataset in raw_datasets:
        n_points = raw_dataset.PointCount
        dataset_id = str(raw_dataset.DataSetId)

        dataset_attrs: dict[str, Any] = {
            'dataset.id': dataset_id,
            'dataset.n_points': n_points,
        }

        data_vars = {}

        for raw_array in raw_dataset.DataArrays:
            array_type = raw_array.DataValueType.name
            values_id = raw_array.DataValuesId

            response = await client.get(f'DataSets/{dataset_id}/{values_id}')
            raw = response.content

            array_attrs = SIGNAL_METADATA.get(array_type, {})
            name = ARRAY_NAMES.get(array_type, _camel_to_snake(array_type))

            if array_type in RANGE_SIGNALS:
                pairs = np.frombuffer(raw, dtype='<i4').reshape(-1, 2)
                data = _decode_range(pairs)  # A for CurrentRange, V for PotentialRange

            elif array_type in FLOAT64_SIGNALS:
                data = np.frombuffer(raw, dtype='<f8')  # explicit LE, not native '=f8'

            elif array_type in STATUS_SIGNALS:
                data = np.frombuffer(raw, dtype='i1')

            elif array_type in INDEX_SIGNALS:
                data = np.frombuffer(raw, dtype='<i4')

            elif array_type == 'Timestamp':
                data = np.frombuffer(raw, dtype='<i8') * 1e-7

            else:
                print(f'Unknown data type: {array_type=}')
                print('  len:', len(response.content))
                print('  hex:', response.content[:32].hex())
                continue

            data_vars[name] = ('point', data, array_attrs)

        ds = xr.Dataset(
            data_vars=data_vars,
            coords={'point': np.arange(n_points)},
            attrs=dataset_attrs,
        )
        ds = promote(ds, technique_id=technique_id)

        datasets.append(ds)

    return datasets
