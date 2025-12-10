from setuptools import setup, find_packages

setup(
    name="streamstitcher",
    version="1.0.0",
    description="A multi-threaded HLS video downloader library.",
    packages=find_packages(),
    install_requires=[
        "requests>=2.31.0",
    ],
    entry_points={
        'console_scripts': [
            'streamstitcher=streamstitcher.cli:main',
        ],
    },
)