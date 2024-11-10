import os
import argparse


def generate_frames(simulation_directory, frames_directory, frames_number):
    #Path of the trajectory file
    trajectory_file = f"{frames_directory}/trajectory.xyz"

    #Create the frames directory
    os.makedirs(frames_directory)

    with open(trajectory_file, 'a') as t_f:
        for i in range(frames_number):
            frame_index = 10 * i
            # Store every frame in a different file
            frame_file = f"{frames_directory}/{i}.xyz"
            os.system(f"python scripts/MD/extract_frame.py -i {simulation_directory}/lammps.traj -o {frame_file} -f {frame_index}")

            #Append all the frames in the trajectory file
            with open(frame_file, 'r') as f_f:
                t_f.write(f_f.read())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract all the frames of the MD simulation")
    parser.add_argument('simulation_directory', type=str, help="Path of the simulation directory")
    parser.add_argument('frames_directory', type=str, help="Path of the directory where frames are stored")
    parser.add_argument('frames_number', type=int, help="Number of timesteps")
    args = parser.parse_args()

    # We only print frames every 10 timesteps
    number_of_frames = (args.frames_number) // 10

    generate_frames(args.simulation_directory, args.frames_directory, number_of_frames)
