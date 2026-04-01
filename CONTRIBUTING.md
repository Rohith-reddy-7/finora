# Contributing to Finora

Thank you for your interest in contributing to Finora! This document provides guidelines and instructions for contributing.

## Code of Conduct

- Be respectful and inclusive
- Follow Python PEP 8 style guide
- Write clear, documented code
- Include tests for new features

## Development Setup

### 1. Clone Repository
```bash
git clone https://github.com/yourusername/finora.git
cd finora
```

### 2. Create Virtual Environment
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Mac/Linux
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
pip install -e ".[dev]"
```

### 4. Setup Pre-commit Hooks
```bash
pre-commit install
```

## Development Workflow

### 1. Create Feature Branch
```bash
git checkout -b feature/your-feature-name
```

### 2. Make Changes
- Write clean, documented code
- Follow PEP 8 style guide
- Add docstrings to functions
- Include type hints

### 3. Add Tests
```bash
# Write tests in tests/
pytest tests/
```

### 4. Run Verification
```bash
# Run full verification
python verify_installation.py

# Run specific tests
pytest tests/test_services.py::TestMLEngine -v

# Check code coverage
pytest --cov=app tests/
```

### 5. Commit Changes
```bash
git add .
git commit -m "feat: Add new categorization feature"
```

### 6. Push and Create PR
```bash
git push origin feature/your-feature-name
```

## Code Style Guide

### Python Style
- Follow PEP 8
- Use 4 spaces for indentation
- Max line length: 100 characters
- Use type hints

Example:
```python
def categorize_transaction(description: str) -> str:
    """
    Categorize transaction by description.
    
    Args:
        description: Transaction description
        
    Returns:
        Category name
    """
    # Implementation
    return category
```

### Docstring Format
Use Google-style docstrings:
```python
def function(arg1: str, arg2: int) -> bool:
    """
    Brief description.
    
    Longer description if needed.
    
    Args:
        arg1: Description of arg1
        arg2: Description of arg2
        
    Returns:
        Description of return value
        
    Raises:
        ValueError: When something is wrong
    """
    pass
```

## Testing Guidelines

### Test Structure
```python
class TestModuleName:
    """Test suite for ModuleName"""
    
    def test_specific_behavior(self):
        """Test specific behavior"""
        # Arrange
        input_data = ...
        
        # Act
        result = function(input_data)
        
        # Assert
        assert result == expected
```

### Test Coverage Targets
- Aim for 80%+ coverage
- Test happy paths and edge cases
- Include error handling tests

### Running Tests
```bash
# All tests
pytest

# Specific file
pytest tests/test_services.py

# Specific test
pytest tests/test_services.py::TestMLEngine::test_training

# With coverage
pytest --cov=app tests/

# Verbose output
pytest -v
```

## Areas for Contribution

### Priority Improvements
1. **Advanced NLP**: Integrate BERT/GPT models
2. **Bank APIs**: Direct bank integration
3. **Frontend Dashboard**: React/Vue UI
4. **Mobile App**: React Native/Flutter
5. **Real-time Alerts**: WebSocket notifications

### Bug Fixes
- Check Issues tab for reported bugs
- Create test case first
- Fix bug
- Submit PR

### Documentation
- Improve README
- Add API examples
- Create tutorials
- Document new features

### Testing
- Add more test cases
- Improve coverage
- Create integration tests

## Commit Message Format

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation
- `style`: Code style
- `refactor`: Code refactoring
- `test`: Adding tests
- `chore`: Maintenance

### Example
```
feat(categorization): Add NLP-based categorizer

Implement advanced NLP model for transaction categorization.
Includes feature extraction and confidence scoring.

Closes #123
```

## Pull Request Process

### 1. Create PR
- Clear title describing the change
- Reference related issues
- Include description of changes

### 2. PR Checklist
- [ ] Code follows style guide
- [ ] Tests added/updated
- [ ] Documentation updated
- [ ] All tests passing
- [ ] No breaking changes

### 3. Review
- Address review comments
- Update PR if needed
- Wait for approval

### 4. Merge
- Squash and merge for clean history
- Delete feature branch

## Reporting Issues

### Bug Reports
Include:
- Description of bug
- Steps to reproduce
- Expected vs actual behavior
- System info (OS, Python version)
- Error messages/logs

### Feature Requests
Include:
- Clear description
- Use cases
- Proposed implementation (optional)

## Performance Guidelines

### Optimization Targets
- Categorization: < 10ms
- Risk scoring: < 50ms
- Anomaly detection: < 100ms
- ML prediction: < 20ms

### Profiling
```python
import cProfile
cProfile.run('function_to_profile()')
```

## Security Guidelines

### Code Review Focus
- Input validation
- SQL injection prevention
- XSS prevention
- Authentication/authorization
- Data exposure prevention

### Secrets Management
- Never commit secrets
- Use environment variables
- Use .env.example for defaults

## Documentation Requirements

### For New Features
1. Update README.md
2. Add docstrings
3. Include usage examples
4. Update QUICKSTART.md if needed

### For Bug Fixes
1. Update relevant docs
2. Add test case
3. Document in changelog

## Release Process

### Version Format
Use semantic versioning: `major.minor.patch`

### Release Steps
1. Update version in `__init__.py`
2. Update CHANGELOG.md
3. Create release PR
4. Create git tag
5. Create GitHub release

## Support

### Questions?
- Check documentation first
- Search existing issues
- Ask in discussions
- Email: support@finora.com

### Need Help?
- Code reviews available
- Mentoring for new contributors
- Pair programming sessions

## License

By contributing, you agree your code will be under MIT License.

---

**Thank you for contributing to Finora! 🎉**

Questions? Create an issue or reach out to the team.
