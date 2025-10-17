import numpy as np
def main(params):
    name = params.get('name','world')
    return {'message': f'你是{name}吗'}
