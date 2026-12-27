from setuptools import setup, find_packages

setup(
    name='ds_service',
    version='2.0.0',
    packages=find_packages('src'),
    package_dir={'': 'src'},
    install_requires=[
        'Flask==3.0.3',
        'kafka-python==2.0.2',
        'pydantic==2.7.1',
        'python-dotenv==1.0.1',
        'regex==2024.4.16',
        'spacy>=3.7.4,<3.9.0'
    ],
)