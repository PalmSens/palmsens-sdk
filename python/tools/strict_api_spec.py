# Download and update the API spec
#
# Upstream declares everything nullable
# We normalize at codegen, fix if the backend ever changes this

import json

import httpx2

from pypalmsens import lablink

url = 'http://localhost:5000/swagger/v1/swagger.json'

outfile = 'schema.strict.json'

# keep `nullable: true` in these models
KEEP_OPTIONAL: list[tuple[str, str]] = [
    ('MeasuringRange', 'Value'),  # These are marked readOnly
    ('MeasuringRange', 'Prefix'),
]

READONLY_OVERRIDES = [
    ('Volt', 'Value'),  # Volt incorrectly marks Value as readOnly
]

response = httpx2.get(url)
api = response.json()
for name, schema in api['components']['schemas'].items():
    props = schema.get('properties')

    if not props:
        continue

    for field, prop in props.items():
        if (name, field) in READONLY_OVERRIDES:
            prop.pop('readOnly', None)  # upstream bug; see note below
            prop.pop('writeOnly', None)
        if (name, field) not in KEEP_OPTIONAL:
            prop.pop('nullable', None)

    schema['required'] = [f for f in props if (name, f) not in KEEP_OPTIONAL]

with open(outfile, 'w') as f:
    print(f'writing {f.name}')
    json.dump(api, f, indent=2)

wirepy = lablink.models._wire.__file__

print(f"""
run this next:

    datamodel-codegen --input {outfile} --input-file-type openapi --output {wirepy} \
    --extra-fields ignore \
    --read-only-write-only-model-type request-response
""")
