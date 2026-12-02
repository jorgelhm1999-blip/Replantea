from setuptools import setup, Extension
from Cython.Build import cythonize
if __name__ == '__main__':
    setup(name='Replantea-core', ext_modules=cythonize([Extension(n,[n+'.py']) for n in ['motor','proyecto','anotaciones','formato_cad']], compiler_directives={'language_level':3,'binding':True}, build_dir='build/cython'))
