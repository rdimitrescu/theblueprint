Workflow goes into multiple branches.
First have the main branch which is meant to only accept PR merges and no direct commits.
Have a dev branch where the development of the product happends. It is the only branch allowed to PR into main.
Any other branches needed (perhaps one per user) go merge inside dev branch.
