# Scripts + Telegram bot + Web interface for controlling Deye inverters (also supports parallel setup with arbitrary count of slave inverters)

I tested it on my **Deye SUN-6K-SG03LP1-EU**, but it also should work on other models from the same series.

If it doesn't work, you can configure registers for your own inverter.

Full manual is coming soon...

For now pls check some screenshots in <a href="images" target="_blank">images</a> folder

<a href="images/time_of_use.png" target="_blank">
  <img src="images/time_of_use.png" alt="time_of_use.png" width="250"/>
</a>

<a href="images/change_parameters.png" target="_blank">
  <img src="images/change_parameters.png" alt="change_parameters.png" width="250"/>
</a>

<a href="images/deyeweb/deyeweb_1.png" target="_blank">
  <img src="images/deyeweb/deyeweb_1.png" alt="deyeweb_1.png" width="250"/>
</a>

## How to build and run

`git clone https://github.com/smirnovhub/my-deye-scripts.git`

`git submodule update --init --recursive`

`cp .env.example .env`

Edit your .env file here

`docker compose build`

`docker compose up -d`

## Disclaimer

This software and associated scripts are provided "as is", without warranty of any kind, express or implied, including but not limited to the warranties of merchantability, fitness for a particular purpose, and non-infringement. In no event shall the authors or copyright holders be liable for any claim, damages, or other liability, whether in an action of contract, tort, or otherwise, arising from, out of, or in connection with the software or the use or other dealings in the software.

**Use at your own risk.**
