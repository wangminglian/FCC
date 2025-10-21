import numpy as np
def main(params):
    name = params.get('name','world')
    return {'message': f'hi {name}'}
