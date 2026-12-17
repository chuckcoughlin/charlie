# Administration

This document describes installation and configuration of the tools used to develop and deploy customizations for our Booster K1 robot, `Charlie`.
The standard setup, configuration and operational parameters are fully documented by Booster Robotics in several manuals. See [Documentation Center](https://docs.booster.tech).

![Charlie](/images/CharlieStanding.jpeg)
```
Charlie Standing
```

***
## Table of Contents <a id="table-of-contents"></a>

  * [Development Tools](#tools)
    * [Booster Studio](#studio)
    * [Docker](#docker_desktop)
    * [Python](#python_ide)
  * [Speech Configuration](#speech)
  * [Accessing the Robot](#commandline)
  * [Logs](#logs)
  * [Updates](#updates)
  * [Deployment](#deployment)
***

## Development Tools <a id="tools"></a>
Code development is on a MacBookPro or iMac version Tahoe 26.6.1.
`git` is the source code control system. We've defined the robot IP
address and the root of the source tree as environment variables
to be used in several of our utility scripts.
```  
     BOOSTER      = booster@10.0.0.245
     CHARLIE_HOME = ~/robotics/charlie
```
The development system needs the booster packages:
```
    python3 -m pip install --upgrade pip
    python3 -m pip install --upgrade booster
    python3 -m pip install --upgrade boosteros
    python3 -m pip install --upgrade booster-sdk
    python3 -m pip install --upgrade mypy
```
NOTE: On MacOSX the latest Python distribution for
`boosteros` is 0.1.0. This version is missing several classes that exist in the Linux distribution
with
in `Docker` and the physical robot. In order to
make the development build *whole*, stub classes can be added with the following:
```
   install_stubs.sh
```
It may be necessary to restart the development machine for this to take
effect.

### Booster Studio <a id="studio"></a>
Booster Studio is the preferred development environment for robot custom agents.
It is available from [Booster Studio](https://studio.booster.tech/#contact).
See
 [Quick Start](https://docs.booster.tech/docs/product-manual/booster-studio/quick-start/download-install) for an initial description. Under the `View` menu, the *Command Palette* lists all actions available with the studio.

 Create a "virtual robot" target device. Name it `Virtual Charlie`. It can be created from the "choose robot"
 option on the right ide of the main menu. Use this virtual robot as the target device
 for development and initial test.

 ## Video Conversion
 Creating a robot motion through video analysis requires an input *.mp4* file of at
 least 720dpi resolution. It must show a single character making rather simple motions -
 no jumping. To make things even more complicated, many of the
 free online tools are infected with malware. Some don't produce editable files.
 This [site](https://yt-mp3.sc) appears to do the job.

 The *Booster Studio* option to create a motion costs 450 "Booster Beans". Outside of China,
 beans can be purchased only through the IOS app. The cost is 350/$10

 ### Docker <a id="docker_desktop"></a>
   `Docker` is used to create a testing container for a virtual image of the robot. The installation guide is [here](https://booster.feishu.cn/wiki/FlUUw1b7IiNxrFkBlnacGhvKnU). You will also be directed here if you attempt to connect to the virtual robot with `Docker` not installed.
   To install click on the "Virtual Robot" to trigger installation of the required resources into the container or tell the AI Assistant to *start docker*.

   Ubuntu and the Booster core is pre-configured inside the Docker container. Python is also bundled there including the *boosteros* and
   *booster_sdk_python* packages. The Python version is 3.10.

   To determine the Docker ids, execute
   ```
     docker ps
   ```
   Place the resulting id in *~/.bashrc*. Export as `DOCKER_ID`. This will be referenced in various utility
   scripts that access the virtual robot. If two instances are listed, select the one that applies to the
   virtual robot. The other is used for building agents.

   To execute utilities within the Docker container, for example:
   ```
      docker exec -it ${DOCKER_ID} /bin/bash
   ```

   The `docker` container distributes the *python* packages to the physical robot. New features
   may make it necesary to update `boosteros` separately. If that is necessary, create a
   stubs package for installation on the
   development machine.
   ```  stubgen -p boosteros -o /tmp

   ```

   The `Docker` Ubuntu distribution is a minimal distribution that does not contain a text editor. To add 'vi':
   ```
      apt-get update && apt-get install -y vim
   ```
   Once 'vi' is added to `docker` it will be transmitted to the physical robot once a build is installed.

   To copy files from within the `docker` container into the MacOSX filesystem, use *docker cp*. For example
   to copy the Python SDK in its entirety to the development machine, make a *boosteros* directoy, then:
   ```
     docker cp ${DOCKER_ID}:/usr/local/lib/python3.10/dist-packages/boosteros ./boosteros
   ```

   Each time the system is restarted, type "start docker" into the `BoosterStudio` AI assistant window or
   start by double-clicking the *docker.app* file.

## Speech Configuration <a id="speech"></a>

  The default speech agent, iChat, interacts with ChatGPT. There are some customizations available for
  Charlie's speech characteristics. These are described in the [Voice Interaction Manual](https://docs.booster.tech/docs/product-manual/k1/voice-interaction/intro).
  Define a custom persona [here](https://hichat.booster.tech/hichathub/agents).
  The current robot's persona, `Charlie`, is bound to our physical robot using
  directions found on the site.

  Speech and hearing options are also available in the simulation environment.

  #### Firmware requirement
  Speech is accomplished by synthesizing text on the robot with `Speech.synthesize(voice=...)`.
  This feature was new with **BoosterOS 1.8.0** (API level **10800**). Consequently
  *agent.toml* declares `min_api_level = 10800`. This causes a *deploy-fail* if an
  older version of the firmware is used.

  Apart from the physical robot, virtual robot images
  are versioned independently. Use at least
  `virtual-robot:0.9.10-alpha-humble` or newer (firmware 1.8.1.2, `boosteros` 1.2.4).
  It may be necessary to update `boosteros` separately in the *docker* container.

  #### Threading
  The framework runs every user callback on one serial thread with a 2 second
  timeout. This means that calls to `Speech.synthesize()`, `wait()`, `wait_for_motion()`
  and other long-running methods must start on a worker thread and return
  immediately with a poll in the main loop testing for a completion flag.

## Accessing the Robot <a id="commandline"></a>
  Neither of my MacOSX development machines have ethernet ports. Consequently first contact with the robot must be made through the Android app using a Bluetooth connection. Using the app a wifi network connection can be configured for subsequent communication with the development system. The robot IP address is visible from the tablet application.
  The default password is: 123456

  ```
    ssh booster@10.0.0.245
  ```
  To setup password-free access, on the development machine:
  ```
    ssh-keygen -t ed25519
    ssh-copy-id booster@10.0.0.245
  ```

## Logs <a id="logs"></a>
Operational logs are available. `ssh` onto the robot and execute:
```
   mkdir -p /home/booster/Downloads/logs
   booster-cli log -st YYYYMMDD-hhMMSS -et YYYYMMDD-hhMMSS \
                       -o /home/booster/Downloads/logs.zip
```
Note that the robot is on Bejing time (15 hours ahead).
Alternatively use the script `view_logs.sh` to list recent log entries.

## Updates <a id="updates"></a>
Software updates for the development system and internal robot are not necessarily released at the same time.

#### Booster Studio
When an update is available for `Booster Studio` a blue notice will appear in the top menu bar. Otherwise to check explicitly, see
`Help->Booster Studio - Check for Updates`.

#### Booster K1
The currently installed version is 1.8.0.9-release-02011-2026-09-14-global.

Instructions for firmware updates are available [here](https://docs.booster.tech/docs/product-manual/k1/firmware-version/software-upgrade/). There are several ways to install an update.

Perhaps the easiest is through `Firmware Upgrade` link on the `Settings` page in the Android app. Place the robot in `DAMP` mode. Make sure both the tablet and robot are fully charged before proceeding. Currently the update barely succeeds on a single battery charge. *(Downloading the update image separately might be a safer option.)*

#### After Update

```
  # Connect to the robot using *ssh*.
  # Check the new firmware version
  cat /opt/booster/version.txt`

  # In firmware version v1.7, the `boosteros` package was not included.
  # Make sure it is there now.
  python3 -m pip list
  # Observe boosteros > 1.3.0 and
  # booster_robotics_sdk_python >= 1.6.5
  # Retrieve sample code
  boosteros-examples
  exit

  # On development system
  cd $CHARLIE_HOME/samples
  rsync -r $BOOSTER:/home/booster/boosteros_examples .

  ```

## Deployment <a id="deployment"></a>
  This section describes the process of installing our custom
  code to the robot.

  Start the robot, setting it in `DAMP` mode. Within `Booster Studio` create a target device that is a
  stand-in for the physical robot. These can be created from the "choose robot"
  option on the right side of the main menu. Connect it and login using user `booster/123456`.

  Then, next to the "Build" button on the main menu bar use the button for "Activate, build, deploy, and run".
  to build and deploy new code onto the physical robot.

  To copy trajectory data files onto the physical robot:
  ```
    deploy.sh
  ```
