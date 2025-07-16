# Screenx Tests

This directory contains tests for the screenx application. The tests are organized into separate files for different components of the application.

## Test Files

- `test_models.py`: Tests for the models defined in `screenx/models.py`
- `test_views.py`: Tests for the views defined in `screenx/views.py`
- `test_utils.py`: Tests for the utility functions defined in `screenx/utils.py`

## Running Tests

You can run the tests using the Django test runner:

```bash
python manage.py test screenx.tests
```

> **Note:** If you encounter an error like "unrecognized arguments: screenx.tests", it might be because there's a custom management command named `test.py` in the `screenx/management/commands/` directory that's overriding Django's built-in test command. The solution is to rename that file to something else, like `refresh_tokens.py`.

Or you can use the provided run_tests.py script:

```bash
cd screenx/tests
./run_tests.py
```

## Writing Tests

When writing tests for the screenx application, follow these guidelines:

1. Create a new test file for each component you want to test (e.g., models, views, forms, utils)
2. Use Django's TestCase class as the base class for your tests
3. Write test methods that test specific functionality of the component
4. Use descriptive method names that indicate what is being tested
5. Include docstrings for each test method to describe what it's testing
6. Use setUp and tearDown methods to set up and clean up test data
7. Use Django's test client for testing views
8. Use Django's assertXXX methods for assertions

## PostgreSQL Extensions in Test Database

RDKit extension is needed when the test database is created, thus screenx.db.backend was implemented. In test settings should be something as, remember the database user needs permissions:

```python
DATABASES = {
    'default': {
        # ... other settings ...
        'ENGINE': 'screenx.db.backends.postgresql',
        'CREATE_EXTENSIONS': [
            'rdkit',
            'unaccent'    # For accent-insensitive text search
        ],
        'TEST': {
            # ... other test settings ...
            'CREATE_EXTENSIONS': [
                'rdkit',
                'unaccent'    # For accent-insensitive text search
            ]
        }
    }
}
```

## Test Coverage

To check test coverage, you can use the coverage.py tool:

```bash
pip install coverage
coverage run --source='screenx' manage.py test screenx.tests
coverage report
```

This will show you how much of the screenx application code is covered by tests.
