# Weather-Aware Truck Routing

Plan a truck trip and compare up to three routes by the weather the truck will meet on the way. Each route is checked at intervals along the road, using the forecast for the time the truck is expected to get there, and one route is recommended.

Live app: https://spotter-zeta-swart.vercel.app

Setup, tests and deployment are covered in [ONBOARDING.md](ONBOARDING.md).

![Three routes from Dallas to Atlanta, with the recommended route coloured by trip risk](docs/trip-risk.png)

## What you can do

- Enter an origin, destination, departure time, load weight and a checkpoint interval of 10, 25 or 50 miles.
- Compare the routes by time, distance, miles at each risk level and worst level.
- Click a checkpoint to see its arrival time, wind, gusts, rain, snow, risk level and any load rule applied.
- Colour the selected route by **Trip risk** (the weather when the truck arrives at each point), or by **Wind**, **Rain** or **Snow** at a chosen hour.
- Move the slider over the 48 hours after departure, or press play, to see the forecast change and where the truck will be.

### Corridor heatmap

The corridor heatmap asked for in the brief is the **Area shading** checkbox. Choose Wind, Rain or Snow, then tick the box to shade the area about 30 miles either side of all the routes. It is off by default so the route colours are easy to read. It follows the same slider as the route line.

![Wind shading along the corridor around all three routes](docs/area-shading.png)

## How risk is rated

Each checkpoint gets a level from 0 to 4.

| Condition | Low (0) | Moderate (1) | High (2) | Severe (3) | No Travel (4) |
|---|---|---|---|---|---|
| Wind, mph | under 25 | 25 to under 35 | 35 to under 45 | 45 to under 55 | 55 or more |
| Rain, in/hr | under 0.10 | 0.10 to under 0.25 | 0.25 to under 0.50 | 0.50 to 1.00 | over 1.00 |
| Snow, in/hr | under 0.5 | 0.5 to under 1.0 | 1.0 to under 2.0 | 2.0 to 3.0 | over 3.0 |

Load rules raise the wind level:

- Wind of 55 mph or more is No Travel for any load.
- Wind of 45 mph or more with a load over 30,000 lb is No Travel.
- Wind of 35 mph or more with a load over 40,000 lb is Severe.

A checkpoint's level is the worst of wind (after the load rules), rain and snow. It stands for the road halfway to the checkpoints on either side, so the miles at each level add up to the length of the route.

## How routes are ranked

Routes are compared on these in order. A later item only matters when the earlier ones are equal.

1. Fewest No Travel miles
2. Fewest Severe miles
3. Fewest High miles
4. Lowest average risk, weighted by miles
5. Shortest travel time

## Assumptions

Where the brief left something open, this is what the app does.

| Question | Decision |
|---|---|
| Wind between two bands, such as 34.6 mph | Bands are continuous and values are not rounded before rating. |
| A value on a shared rain or snow boundary, such as 0.25 | It belongs to the higher band. Exactly 1.00 in of rain and 3.0 in of snow stay Severe, because No Travel means more than that. |
| Several conditions at once | The worst one sets the level. |
| A load of exactly 30,000 or 40,000 lb | Not raised, because the rules say greater than. |
| Where No Travel fits in the ranking | It is compared first, ahead of Severe. |
| Every route has No Travel miles | The app shows "Do not depart" and labels the top route "Least risky". |
| Sustained wind or gusts | Risk uses sustained wind. Gusts are shown for information. |
| Slider start | Hour 0 is the departure time, so it stays useful for later departures. |
| Time zones | Departure is entered in the origin's local time. Arrival times are shown in each checkpoint's local time. |
| Long trips with short intervals | The weather service limits locations per minute, so above 500 locations the weather grid gets coarser than 0.1 degree. |

## Known limitations

- The truck routing service rejects trips over about 930 miles (1,500 km). Those trips, and trips made while it is down, use a car profile for roads and driving times, and the app says so.
- Routing, weather and place search use free public services with rate limits. A long trip can take up to a minute, and the forecast layers may load later than the routes.
- Driver rest breaks and hours of service are not included, so arrival times assume continuous driving.
- Fewer than three routes are shown when no sufficiently different ones exist.
- The forecast covers 16 days. A trip that ends later than that is rejected.
- The area shading is estimated from at most 300 points, so it is coarser than the checkpoint values, especially on long trips.
- Results are cached in memory, so the cache is lost when the server restarts.

## Built with

Django and Django REST Framework, React with TypeScript and Vite, and MapLibre GL. Routes come from [Valhalla](https://valhalla.openstreetmap.de) with [OSRM](https://project-osrm.org) as a fallback, weather from [Open-Meteo](https://open-meteo.com), place search from [Photon](https://photon.komoot.io) and map tiles from [OpenFreeMap](https://openfreemap.org).
