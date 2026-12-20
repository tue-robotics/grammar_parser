from pathlib import Path

from setuptools import find_packages, setup

package_name = "grammar_parser"

package_share = Path("share", package_name)

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages("src"),
    package_dir={"": "src"},
    data_files=[
        (
            Path("share", "ament_index", "resource_index", "packages").as_posix(),
            [Path("resource", package_name).as_posix()],
        ),
        (package_share.as_posix(), ["package.xml"]),
    ],
    scripts=["scripts/test_grammar", "scripts/visualize"],
    python_requires=">=3.8",
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Loy van Beek",
    maintainer_email="loy.vanbeek@gmail.com",
    description="Context free grammar parser tools",
    license="TODO",
    extras_require={"test": ["pytest"]},
)
