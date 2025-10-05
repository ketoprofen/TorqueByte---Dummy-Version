import unittest
import sys
import os
import configparser
import tempfile
import shutil

def setup_test_environment():
    """Set up the test environment."""
    print("Setting up test environment...")
    
    # Create a backup of the original config.ini
    if os.path.exists('config.ini'):
        shutil.copy('config.ini', 'config.ini.bak')
    
    # Check if we need to create a test database config
    if not os.path.exists('config.ini.test'):
        # Create a test config based on the original
        config = configparser.ConfigParser()
        if os.path.exists('config.ini'):
            config.read('config.ini')
            
            # Modify database name for testing
            if 'database' in config:
                db_name = config['database'].get('name', '')
                if db_name:
                    config['database']['name'] = f"{db_name}_Test"
            
            # Write test config
            with open('config.ini.test', 'w') as f:
                config.write(f)
    
    # Use the test config
    if os.path.exists('config.ini.test'):
        shutil.copy('config.ini.test', 'config.ini')

def restore_environment():
    """Restore the original environment."""
    print("Restoring original environment...")
    
    # Restore original config.ini
    if os.path.exists('config.ini.bak'):
        shutil.copy('config.ini.bak', 'config.ini')
        os.remove('config.ini.bak')

def run_tests():
    """Run all tests."""
    # Discover and run tests
    test_loader = unittest.TestLoader()
    test_suite = test_loader.discover('.', pattern='test_*.py')
    
    # Run tests
    test_runner = unittest.TextTestRunner(verbosity=2)
    result = test_runner.run(test_suite)
    
    return result

if __name__ == '__main__':
    try:
        # Set up test environment
        setup_test_environment()
        
        # Run tests
        print("\nRunning tests...\n")
        result = run_tests()
        
        # Print summary
        print("\nTest Summary:")
        print(f"  Ran {result.testsRun} tests")
        print(f"  Failures: {len(result.failures)}")
        print(f"  Errors: {len(result.errors)}")
        print(f"  Skipped: {len(result.skipped)}")
        
        # Exit with appropriate code
        sys.exit(len(result.failures) + len(result.errors))
        
    except Exception as e:
        print(f"Error running tests: {e}")
        sys.exit(1)
        
    finally:
        # Always restore the environment
        restore_environment() 