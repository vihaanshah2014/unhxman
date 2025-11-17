from setuptools import setup, find_packages

setup(
    name="unhxman",
    version="1.0.0",
    description="Aggressive trading-focused chess engine powered by Stockfish",
    author="vihaanisuganda",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    python_requires=">=3.10",
    install_requires=[
        "python-chess>=1.999",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
        ],
        "train": [
            "numpy>=1.24.0",
            "scikit-learn>=1.3.0",
            "pandas>=2.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "unhxman-gui=scripts.run_gui:main",
            "unhxman-uci=scripts.run_uci:main",
        ],
    },
)

