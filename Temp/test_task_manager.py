import unittest
from Temp.task_manager import TaskManager

class TestTaskManager(unittest.TestCase):
    def setUp(self):
        self.tm = TaskManager()

    def test_create_task(self):
        task_id = self.tm.create_task('task1', 'Test task', [
            {'id': 'stage1', 'description': 'First stage'},
            {'id': 'stage2', 'description': 'Second stage'}
        ])
        self.assertEqual(task_id, 'task1')
        self.assertIn('task1', self.tm.tasks)

    def test_start_task(self):
        self.tm.create_task('task1', 'Test task', [{'id': 'stage1', 'description': 'First stage'}])
        result = self.tm.start_task()
        self.assertEqual(result, 'Task started')
        self.assertEqual(self.tm.state, 'running')

    def test_execute_stage(self):
        self.tm.create_task('task1', 'Test task', [{'id': 'stage1', 'description': 'First stage'}])
        self.tm.start_task()
        result = self.tm._execute_stage()
        self.assertEqual(result, 'Stage stage1 completed with result: First stage')
        self.assertEqual(self.tm.progress, 1)

    def test_check_completion(self):
        self.tm.create_task('task1', 'Test task', [{'id': 'stage1', 'description': 'First stage'}])
        self.tm.start_task()
        self.tm._execute_stage()
        result = self.tm._check_completion()
        self.assertEqual(result, 'Task completed')
        self.assertEqual(self.tm.state, 'completed')

    def test_save_and_load_state(self):
        self.tm.create_task('task1', 'Test task', [{'id': 'stage1', 'description': 'First stage'}])
        self.tm.start_task()
        self.tm._execute_stage()
        self.tm.save_state()
        result = self.tm.load_state('task1')
        self.assertEqual(result, 'State loaded')
        self.assertEqual(self.tm.progress, 1)

if __name__ == '__main__':
    unittest.main()