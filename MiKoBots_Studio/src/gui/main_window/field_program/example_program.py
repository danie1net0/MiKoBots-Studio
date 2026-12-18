""" The program a new file starts with. """

# Joint moves are relative and the list is sized from the robot, so the example runs on
# every arm, whatever its number of joints, in the simulation and on the real robot.
EXAMPLE_PROGRAM = """from robot_library import Move

robot = Move()

still_joints = [0] * (robot.number_of_joints - 1)

robot.JogJoint([10] + still_joints, 50, 50)
robot.JogJoint([-10] + still_joints, 50, 50)
"""
