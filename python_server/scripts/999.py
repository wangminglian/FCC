import numpy as np
def main(params):
    name = params.get('name','')
    tp = params.get('tp','')
    return {'message': f'999函数 {name},tp:{tp}'}
