def main(params):
    return {'message': 'hi ' + str(params.get('name','world'))}
