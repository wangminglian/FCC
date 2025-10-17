import numpy as np 
def main(params):
    """Example Python script. Edit and save to test.\n    params: dict from request body"""
    name = (params or {}).get('name','world')
    return {'message': f'哈哈 {name}'}
