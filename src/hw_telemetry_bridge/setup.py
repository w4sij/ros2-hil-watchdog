from setuptools import setup

package_name = 'hw_telemetry_bridge'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Robotics Engineer',
    maintainer_email='dev@example.com',
    description='Hardware telemetry bridge',
    license='MIT',
    entry_points={
        'console_scripts': [
            'telemetry_bridge = hw_telemetry_bridge.bridge_node:main',
        ],
    },
)
