from setuptools import setup, find_packages

with open("requirements.txt") as f:
    install_requires = f.read().strip().split("\n")

setup(
    name="zefire_market_rates",
    version="1.0.0",
    description="Custom ERPNext app for daily gold and diamond price updates",
    author="Zefire Jewellery",
    author_email="youremail@example.com",
    packages=find_packages(),
    zip_safe=False,
    include_package_data=True,
    install_requires=install_requires,
)
