To thoroughly test the `process_csv_statistics` function, we should consider a variety of test cases, including both normal operation and edge cases. Below are pytest tests designed to cover these scenarios. These tests will require the `pytest` and `pandas` libraries for creating test CSV files on-the-fly.

### Test Setup

First, ensure you have pytest installed. If not, you can install it using pip:

```bash
pip install pytest pandas
```

Then, create a file named `test_process_csv_statistics.py` and include the following imports and setup code:

```python
from tempfile import NamedTemporaryFile

import pandas as pd
import pytest
from your_module import process_csv_statistics  # Adjust the import path as necessary


def create_csv(data, header=True):
    """
    Utility function to create a temporary CSV file.

    :param data: List of dictionaries representing rows in the CSV.
    :param header: Whether the first row includes headers.
    :return: The file path of the created temporary CSV file.
    """
    temp_file = NamedTemporaryFile(mode='w', delete=False, newline='', suffix='.csv')
    df = pd.DataFrame(data)
    df.to_csv(temp_file.name, index=False, header=header)
    temp_file.close()
    return temp_file.name
```

### Test Cases

Below are the pytest tests covering various scenarios:

#### Test Non-Existent File

```python
def test_non_existent_file():
    non_existent_file = "non_existent_file.csv"
    assert process_csv_statistics(non_existent_file) is None
```

#### Test Empty CSV File

```python
def test_empty_csv():
    file_path = create_csv([])
    assert process_csv_statistics(file_path) == {}
```

#### Test CSV With Only Headers

```python
def test_csv_with_only_headers():
    file_path = create_csv([{}])
    assert process_csv_statistics(file_path) == {}
```

#### Test CSV With Non-Numeric Columns

```python
def test_csv_with_non_numeric_columns():
    data = [{'Name': 'Alice', 'Age': '30'}, {'Name': 'Bob', 'Age': '25'}]
    file_path = create_csv(data)
    stats = process_csv_statistics(file_path)
    assert 'Name' not in stats
    assert 'Age' in stats
    assert stats['Age']['count'] == 2
```

#### Test CSV With Mixed DataTypes

```python
def test_csv_with_mixed_data_types():
    data = [{'Value': '10', 'Flag': 'True'}, {'Value': '20', 'Flag': 'False'}]
    file_path = create_csv(data)
    stats = process_csv_statistics(file_path)
    assert 'Value' in stats
    assert 'Flag' not in stats
    assert stats['Value']['mean'] == 15
```

#### Test CSV With Missing Values

```python
def test_csv_with_missing_values():
    data = [{'Value': '10'}, {'Value': ''}, {'Value': '20'}]
    file_path = create_csv(data)
    stats = process_csv_statistics(file_path)
    assert stats['Value']['count'] == 2
    assert stats['Value']['mean'] == 15
```

#### Test Standard Deviation Calculation

```python
def test_standard_deviation_calculation():
    data = [{'Value': '1'}, {'Value': '2'}, {'Value': '3'}]
    file_path = create_csv(data)
    stats = process_csv_statistics(file_path)
    assert stats['Value']['std_dev'] > 0
```

#### Test Single Value Standard Deviation

```python
def test_single_value_std_dev():
    data = [{'Value': '100'}]
    file_path = create_csv(data)
    stats = process_csv_statistics(file_path)
    assert stats['Value']['std_dev'] == 0
```

### Running the Tests

Save the `test_process_csv_statistics.py` file and run the tests using the following command in your terminal:

```bash
pytest test_process_csv_statistics.py
```

Make sure to adjust the import statement in the setup section to match the location of your `process_csv_statistics` function. These tests cover basic functionality, error handling, and edge cases to ensure the function behaves as expected under various conditions.
