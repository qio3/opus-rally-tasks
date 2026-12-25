# Rally driver motion | Hands, controls and footwork

**Keep the left palm on the rim when it is the only support.** Let the rim run through the web between the thumb and index finger. Reposition the elbow and roll the glove as the hand crosses the crown. Reserve a visible lift for a transfer that actually needs clearance.

The companion [hands_motion.json](research/hands_motion.json) contains 73 observation windows, sampled coordinates, 14 states, 72 phase keys, 19 hand shapes and verification results. This is a read-only study and a proposed animation specification. No game assets or physics were changed.

[Left-hand diagnosis](#left-hand-diagnosis) · [Reference motion](#reference-motion) · [Planner](#planner) · [Pose data](#pose-data) · [Footwork and body](#footwork-and-body) · [Observation log](#observation-log) · [Verification](#verification)

| Evidence level | Use |
|---|---|
| **Screen** | Frame intervals, marker positions, visible contact, glove shapes and inferred roles. Times include any camera retiming. |
| **Game** | Values from the checked source, rig and uncompressed pose data. Separate main, car and physics working copies may differ. |
| **Proposal** | Timing choices, joint targets, 3D clearance, shoulder offsets, load, variation and guards. These need a new pose bake and an in-engine pass. |

### First passes to animate

| Reference | Visible motion | Starting point for this car |
|---|---|---|
| Owner wet_02, 14.23–16.63 s | −44° to +53° with both gloves on their buttons | Keep both material anchors, vary forearm roll and elbow height |
| Monte C02, 44.18–44.44 s | Open L web rises and rolls across the crown | Catch the moving arc without a stationary angular pause |
| DirtFish C07 and C13 | In 300 ms the rim outruns L by about 39° and 23° | Use `solo_feed` with zero carrier lift and at least 0.70 support |
| DirtFish C10 and C16 | R resets 100° in 434 ms and 65° in 267 ms | Shape the slide around 240°/s mean relative travel |
| Hyundai P02 and P05 | Upper fingers curl, blade returns before full rewrap | Keep the 85 ms visual stop and 380 ms finger recovery |
| DirtFish DF1 and Hyundai HY1 | Cupped reach, wrap, sharp tug, thumb opens first | Follow the 160/70/hold/70/200 ms simulation phases |
| WRC WF01, WF02, WF04 | Left boot presses the centre brake in 360/160/200 ms | Sample the real pedal state, keep heel and sole constrained |

## Left-hand diagnosis

Ranked by likely visibility in the cockpit. The source changed during the review. The main visual copy retained the 30/12 mm hop described in the brief. The car worktree changed from that approach to a staged `lift` shader. The hop distances and 0.55 opening threshold below apply to the original path only. The [second shader check](#second-shader-check) separates the newer behaviour. Neither source inspection identifies the binary that produced a particular played frame.

1. **The only remaining hand can appear to release.** With R at the lever, the simulation still advances L through a 240 ms regrip and scales the lift sine by 0.35. At its peak that gives 10.5 mm toward the driver, 4.2 mm radially out and about 70% of the shader's opening blend. Make this a separate `solo_feed` state. Keep the web and lower fingers loaded, zero the translation biases and let the spoke move relative to the hand. Reserve L before R starts away. See C07 and C13.
2. **The low L glove cuts through the rim during the hop.** At L −60° the closed pose has no sampled glove vertices more than 2 mm inside an ideal tube. At the same angle and full hop there are 2,148 of 86,742. At +60° there are 206. R shows the mirror problem at +60°. Opening and translating the glove together moves curled fingertips through the rear of the tube. Unhook the thumb, roll the palm, clear the pads, then lift if required. A lower global lift alone cannot fix the path.
3. **The endpoints have incompatible velocities.** The angular transfer already uses cubic smoothstep in both inspected planners. It blends a frozen departure angle toward a moving, clamped destination. Initial angular speed is zero even when the wheel is moving. The original 200 ms sine hop starts at 471 mm/s normal and 188 mm/s radial and ends at the opposite speeds. Opening saturates for the middle 125.9 ms. Interpolate the material coordinate, inherit wheel speed and give the fingers independent phases.
4. **The hand changes purchase too readily and runs into a pose limit.** The 57°/66° choice uses the sign of the current wheel angle. A return through that angle can need the opposite role. The visual table ends at ±70°. A clamped hand can look as though it is skating. S01 shows the right glove staying high near a stripe reading of −85°. S02 shows L continuing past the top. Forecast the reversal first. Expand and validate the pose table before expanding its input range.
5. **The low forearm and high shoulder have too few degrees of freedom.** Roll and swivel already vary. For L, beta is 15 + 0.6h, gamma is 45°, and swivel clamps −25 − 0.8h to [−45, 20]°. The slope changes at −56.25° and +25°. Shoulder offsets stay at +26 mm forward and +36 mm up. The old L pose at −70° shows about 61° forearm-to-hand axis mismatch. Re-solve the elbow plane and allow clavicle reach. Simply extending the old formula to −95° misses the desired wrist by 29 mm.
6. **The fingers and cuff share too much motion.** The original open bake scales fist rotation vectors by 0.45. One uniform blends all digits. A separate indexed delta exists for the paddle finger. Bake thumb, support, reach and closure separately. Drive wrist and cuff from the same solution. The later worktree already removed the binary sleeve hop and guarded the normal division. Check contact and phase alignment through the new blend.

### Source map

The timing contract is `opus-rally/docs/CONTROLS.md`. In the main visual copy, `game/car/visual/car_visual.gd::_pull` contains local finger timing. In the inspected `opus-rally-wt/car` copy, `_fingers`, `_finger`, `_arm` and `_hands` consume published fields. Once nonzero hand angles have been seen, live non-film motion uses those values. The fallback `_own_hands` and `_new_grip` can still behave differently. The fallback favors half turns and searches −54° to +54° in 4° steps. The physics planner also tries blade-friendly 60° multiples.

The tick producer is `opus-rally-wt/physics/game/car/physics/driver_hands.gd` with publication in `vehicle.gd`. Change scheduling there and keep playback consistent. In `car/game/car/visual/skin.gdshader` glove vertices interpolate linearly between 5° samples. The index table uses hand angle and relative wheel angle. A wider range needs corresponding rows, packing, lighting, shader addressing, finger coverage and cuff checks. Inspect `car/tools/car/{driver_keys,lever_hand,footwork}.py` and `3d test 5.6/scripts/driver_geo.py` together. The vehicle owns the clock.

## Reference motion

**Fixed grip.** In the owner's first 20 seconds, wet_01 moves +35° → −48° → +41° and wet_02 reaches −44° and +53°. The buttons stay beside the same gloves. This supports carrying roughly 45–55° each way with both hands. It gives no release threshold. A single hand can go substantially farther. High up, the back of the glove turns toward the camera, the elbow rises and the forearm reaches across the hub. Low down, the elbow falls beside the torso and the wrist rolls around the tube.

**Roles.** On a clockwise input from home R draws the near side down and L pushes the left side up. Before an extended clockwise turn R can take a higher purchase while L continues across the top. On a counterclockwise input L can reset first and R drives up. If the low hand can finish the reversal without changing purchase, both stay. Steering rate and the next demand determine these roles. In countersteer the geometrical inside of the road bend can be the wrong guide. With R away, L may push, pull and then meter the return in one action. No fixed L-first or R-first rule is supported.

**Monte Carlo from the helmet.** C01–C03 are one rapid exchange. R catches and rises while the stripe traverses +54° to −62° in 167 ms. On the opposite correction L rises into view and cups the upper left within about 67 ms from f2652 to f2656. The glove continues across the crown as the stripe races away. R catches low on the next reversal. In S02 L crosses the crown with the thumb visibly projecting along the inside. The glove patch rotates continuously. Watch the changing web angle and forearm silhouette.

The next readings use the line between the O and P centres on the left glove patch. Positive is clockwise from screen horizontal. Allow roughly 6–12° per read. Camera roll, perspective and fabric all contribute. Never apply these image angles directly to a wrist joint.

| Event | Frames | Glove image angles, ° | Elapsed ms |
| --- | --- | --- | --- |
| S02 | 6140 6142 6144 6146 6148 6150 | -49.2 -33.7 -17.4 -3.2 11.7 21.4 | 167 |
| C02 | 2658 2660 2662 2664 | -4.8 15.5 27 32.8 | 100 |

**Unwind.** D1L and D3L are the strongest evidence for the left hand. Over roughly 300 ms the stripe travels farther than the L web. Some relative motion comes from wrist roll. A controlled feed fits both sequences. In D2L the difference is small enough to be ambiguous. DF4 shows the opposite allocation. From f7104 to f7129 L follows about 63° of the 64° return while R travels just 34°. The R thumb comes up, the rim feeds past it, then both hands track the rim again. Most of that change takes about 200 ms. During DF1 the wheel is already unwinding as R fingers fan open. R grabs a moving quadrant and carries it over the top while L disappears below frame. L returns low with partly open fingers. Once it supports the wheel R slides up to reset. Avoid a symmetric return to 9 and 3 on a timer.

**Two clean changes of purchase.** In C10 R opens near 5 o'clock and travels approximately 100° in 434 ms. In C16 travel is about 65° in 267 ms. At the game radius these correspond to about 278 and 180 mm along the arc, with mean image rates of 231 and 244°/s. The fastest short spans approach 360–390°/s. R accelerates from a small thumb release, maintains a C shape through the middle and closes as it slows. L remains planted. No substantial air gap is evident. Several other catches show only one end of the exchange. Crossing sleeves or a hand leaving the crop cannot establish an airborne transfer.

**Fine inputs.** S05 includes 32 and 74°/s net changes over quiet intervals and about 180–200°/s during a sharper correction. The wet-road reversal briefly averages 315°/s. S04 averages about 400–530°/s over selected stretches. Short Monte hairpin windows reach roughly 700–900°/s. These are selected means. At 100 ms, even a 10° endpoint error can move a rate by 100°/s. Avoid differentiating adjacent noisy angles. Near centre, modulate thumb pressure, curl and forearm rotation with effort. S03 has a small apparent overshoot comparable with reading error. Keep the contact fixed and settle the forearm.

### Coupled motion of wheel and web

First and last common frames require both stripe and hand. Arc equivalents use a 159 mm radius. Relative angle is change of web azimuth minus wheel rotation. A positive arc follows clockwise travel. It includes projection and hand roll. C10 starts before its first usable stripe sample.

| Track | Frames | ms | Stripe ° | Web ° | Relative ° | Arc mm |
| --- | --- | --- | --- | --- | --- | --- |
| D1L | 2092–2101 | 300 | 142.4 → -9 | 51 → -61 | 39.4 | 109.3 |
| D1C | 2150–2160 | 334 | -74.1 → 10.5 | -146 → -88 | -26.6 | -73.8 |
| D1R | 2185–2192 | 234 | -9 → -9.7 | 124 → 60 | -63.3 | -175.7 |
| D2L | 3444–3454 | 334 | 13.7 → -75.4 | -38 → -137 | -9.9 | -27.5 |
| D3L | 4640–4649 | 300 | 120.9 → 18.5 | 33 → -46 | 23.4 | 64.9 |
| D3C | 4704–4712 | 267 | -83.7 → -5.4 | -129 → -60 | -9.3 | -25.8 |
| D3R | 4718–4726 | 267 | -1.3 → -2.5 | 154 → 89 | -63.8 | -177 |
| D2C | 3462–3474 | 400 | -77.3 → -16.7 | -129 → -72 | -3.6 | -10 |
| D4L | 7104–7129 | 834 | 84.5 → 20.8 | 12 → -51 | 0.7 | 1.9 |
| D4R | 7104–7129 | 834 | 84.5 → 20.8 | 147 → 113 | 29.7 | 82.4 |

## Planner

### Coordinate system

Use the driver's L and R. In wheel space X points right, Y points to 12 o'clock and N points toward the driver. In the film source the axes are right, forward and up. The wheel plane tilts 15.45°. Units are degrees, milliseconds and millimetres. Outer diameter is 350, tube diameter 32 and centreline radius 159. The nominal “9 and 3” positions in this rig are −80° and +80°.

```text
side = -1 for L, +1 for R
W = continuous steering-wheel angle
g = W - h                              # unwrapped material offset
h = hand_angle relative to home
g = lerp(g0, g1, q)                    # during rim transfer
h = W - g
u = -side * h                          # positive on the rising side from home
phi = 80 * side + h
er = (sin(phi), cos(phi), 0)
et = (cos(phi), -sin(phi), 0)          # increasing phi
en = (0, 0, 1)
arc_mm = 159 * radians(g0 - g1) * q + T
Q = (159 + R) * er + T * et + N * en
back = cos(beta) * er + sin(beta) * en
d = cos(gamma) * (sin(beta) * er - cos(beta) * en) - side * sin(gamma) * et
palm_reference = Q + 31 * back
wrist = palm_reference - d * 0.70 * projected_rest_wrist_to_knuckles
```

Evaluate h before phi each tick. Convert degrees to radians inside trig functions. `Q` is the carrier on the tube axis. T, R and N are residual offsets from that moving carrier. Do not add arc length again as a linear translation. Hold `g` fixed when planted. A sliding hand has `q` progress and no hop. The same `q` continues through release, flight and land. At settle, keep the new `g`. A moving wheel contributes its velocity even at zero slope of `q`.

The palm reference can pass to either side of the wheel plane. At neutral beta 15° it is about +8 mm in N. At beta −18.8° it is about −10 mm, supported radially outside the tube. At beta 66.4° it is about +28 mm. The tube spans −16 to +16 mm at its centre radius. A fingertip pad centre directly behind it may be near −23 to −27 mm with glove thickness and finger radius included. That range is an anatomical starting guess. Roll around the tube before pulling that pad forward.

### Selection at the physics tick

1. **Read intent.** Use actual W and filtered rate (35 ms response), wanted steering, queued shift, lever request, pedal positions and committed contacts. Predict at 60 and 150 ms with the existing steering rate limits. Cap predictor input at ±900°/s and requested angle at ±170° for this setup. Steering always continues.
2. **Estimate effort.** Without torque use `E = clamp(max(abs(filtered_rate) / 350, abs(W150 - W) / 52.5), 0, 1)` with 45 ms load response. Sample `hold` around 0.5 for a normal grip. Ease toward 0 at rest and toward 1 under load. Drive `pull` with E on the working hand. Advance the high pushing elbow. Swap roles after 65 ms of consistent reversal intent, or immediately on a confirmed hard reversal above 550°/s. Blend arm posture from its current pose over about 35 ms. Keep the contact locked.
3. **Predict reach.** Test both hands at current and forecast `u`. Comfortable is −55° to +75°, extended is −85° to +130° only with the proposed bake. Require wrist reach ≤545 mm and forearm-to-hand axis mismatch ≤40° in this rig. Within 10° of a limit prepare a change. If a reversal is imminent and the forecast is reachable, stay planted. Above 350°/s consider the longer forecast early and retarget every tick.
4. **Allocate support.** Before unloading one hand, the other must have a verified contact, load ≥0.70 and 25 ms of stable purchase. Reserve it until the new hand passes the same test. Verify actual pad or web contact. With R going to the lever, L can only hold, pull, perform a supported paddle stroke or use `solo_feed`. If R is requested during an L transfer, recover L contact before committing R. If a queued shift would make both hands unavailable, the queue waits.
5. **Pick a destination.** For sustained clockwise work aim the renewing hand near h = −30°, for counterclockwise near +30°. Prefer patches with future reach, then a needed blade, then low travel. Ignore changes within 6° of the old g. For the current layout let `p = abs(wrap(80*side - g, -180, 180))`. Use `p < 64` or `118 < p < 152`, plus dedicated fitted spoke grips within 0.5° of g = 0 or 180 modulo 360. Validate the path separately. Keep at least 38° angular separation for two hands in the same rim layer and test actual gloves and crossed forearms in 3D.
6. **Choose movement.** Prefer `slide` if the web can stay on the tube and the thumb clears the swept spokes. Give a slide `clamp(1000*abs(delta_g)/240, 160, 460)` ms before variation. Check peak relative speed against 400°/s. Use `solo_feed` for L alone, typically 300 ms, 180–360 ms allowed, up to about 40° per pass. Keep support on the outer tube even if the thumb must come off a spoke. Only a verified second anchor permits `release → flight → land`. Nominal times are 55 + 110 + 55 ms to seat, then 75 ms of settling. Vary flight within 85–190 ms. Check peak relative transfer rate against 950°/s. Lengthen, shorten the arc or replan if the sampled derivative exceeds the bound.
7. **Handle interruption.** Before liftoff blend back onto the original legal patch. In flight preserve transform and velocity and choose the closest feasible moving landing. Reconstruct the first 35 ms with a matched-velocity Hermite segment. If neither plan is valid, keep an outer-palm guide and feed the moving surface under it with the thumb clear. Flag missing poses for a new bake. A clamped hand alone cannot guarantee contact.
8. **Come home opportunistically.** When |W| <27° and speed <60°/s for 180 ms, restore displaced grips with material error over 12°. Exit the calm band above 33° or on renewed steering. Restore one at a time, favoring the next blade. Use normal reversal motion to recover the home patch when possible.

The source still uses ±70° keys, 200 ms ordinary and 240 ms solo clocks. A compatibility pass must fit these phases to published time or shorten the arc. For example, fit the first 220 ms of a free transfer to the existing 200 ms and let settling affect only available joints. Choose an earlier supported feed if the transfer cannot fit safely. Full adoption requires the simulation to publish state, monotone phase, origin and destination `g`, support and blade assignment alongside current values. Sine lift by itself cannot distinguish takeoff and approach.

### Transition table

| From | To | Condition |
| --- | --- | --- |
| hold | pull | demand rises in a reachable sector, anchor material g |
| pull | hold | load falls or reverses without loss of reach |
| hold / pull | slide | feed needed, sweep clear and opposite hand reserved |
| hold / pull | solo_feed | only L supports, release and flight forbidden |
| solo_feed | hold / pull | reach and load recovered, new purchase secured |
| slide | hold / pull | new purchase loaded or reversal cancels feed |
| hold / pull / slide | release | far re-index or spoke obstruction, other anchor verified and reserved |
| release | flight | web and pads clear, sweep valid and support locked |
| release | land | cancel before departure, same or closest legal patch |
| flight | land | approach moving legal patch, tangential velocity matched |
| land | settle | closed contact with stable new material coordinate |
| settle | hold / pull | transfer accepted and secondary motion damped |
| hold / pull | paddle | queued blade reachable over forecast, no transfer on this hand |
| paddle | hold / pull | blade returned and finger rewrapped, or accepted repeat from live pose |
| hold / pull | lever_reach | R only, L has stable contact, R blade clear |
| lever_reach | lever_pull | R wrap sufficient and published travel begins |
| lever_reach | lever_return | aborted before actuation, start at current transform and velocity |
| lever_pull | lever_hold | at stop, request or minimum dwell active |
| lever_hold | lever_reset | release permitted by simulation |
| lever_reset | lever_return | lever at rest, R fingers clear |
| lever_return | settle | R back on a legal rim patch, load established |

### Contacts and variation

For each sampled glove-surface point in wheel space use `gap = hypot(hypot(x,y) - 159, z) - 16`. For a capsule subtract its radius too. Test actual spokes, blades, lever cylinder, cockpit, other forearm and glove separately. For held contact target a nonnegative gap within 1 mm on support pads. Keep at least 2 mm free clearance for detached surfaces. Sweep with at most 1 mm movement of the fastest proxy per substep or use continuous collision tests. A temporal sample rate alone is insufficient.

If an opening fingertip intersects, rotate it around the tube, change thumb opposition or reduce curl before lifting. Re-solve arm IK after any carrier correction. On arrival match tangential speed first, then hook the middle and ring fingers, seat the web and close the thumb. Resolve contact on the mesh after interpolation too. Never use transparency or a through-rim shortcut. A projected crossing of sleeves can be correct while collision between the two sleeves is always a failed pose.

Seed once per run, manoeuvre index and hand. Apply a duration multiplier of 0.92–1.09 before committing a new simulation event. Permit ±3° landing bias on legal free sectors, ±2° elbow swivel, ±1.5° wrist bias, ±3° soft-finger curl, ±6 ms internal finger staggering and 0.85–1.15 times flight N. Fade perturbations at constraints. Keep locked-grip drift at 0°, settling twist within 2° and event order unchanged. Never jitter a clock, an engaged blade or the wheel itself. The two clear resets differ in arc as well as time. Their similar mean rates favor distance-based duration over random duration.

### Paddle

The Hyundai profile shows four inward excursions lasting about 160 ms and one opposite excursion lasting 120 ms to the first recovered frame. P02 suggests middle and ring involvement. In P05 the upper digit, probably index, extends at f3676–3680, curls at 3681–3684, reopens at 3685–3688 and settles by 3691. That gives about 200 ms to the first curl, 280 ms from its onset to the readable 6 and 600 ms for the broader reach-to-grip gesture. The palm and thumb stay seated. P07 shows a mild left input during a shift. No same-hand airborne pull, required waiting period or visible electrical click is established. P03 and P04 are 1,480 ms apart in one shot. That interval is not a lockout measurement.

For the game's rotating blades the index leads and middle follows. Retain ring, little finger and thumb contact. Fit the index tip to the actual moving face from the first blade travel. Treat the P02 grouping as an optional alternate pose after clearance tests. The measured Hyundai push is no reason to add a push command to this car. The seven selected Monte gear changes coincide with a separate silver lever. Its motion and the adjacent shorter control must not be mistaken for paddle or handbrake timing.

| Hand | Down blade g | Up blade g |
|---|---|---|
| L | −25° to +10° | −135° to −100° |
| R | +100° to +135° | −10° to +25° |

Test unwrapped g at both forecasts and actual reach at the click. Steering can continue. Use the occupied hand only after its blade is free and its fingers can return. Another hand may move if support holds. Keep the one-slot queue and the documented upshift wait with R on the lever. The inspected physics also considers cross-hand availability. Exercise that edge case against the contract before enabling it. Current manual fallback after roughly 250 ms can choose a nearest hand outside a clean reach. Plan earlier, log a missed reach and preserve the actual gearbox event. Never draw an impossible finger stretch.

**Game clock.** Outward finger motion lasts 75 ms. Blade runs in from 55 to 85 ms, stays to 160 and returns by 210. The nominal visual click is 85 ms, the tick gate is 82.5 ms and gear engagement is about 115 ms. Finger recovery runs from 190 to 380 ms. The next order may start at 208.3 ms. The same hand normally waits for the 380 ms rest point before a grip transfer. During urgent recovery the remaining finger clock can run at 3×. For a repeat above 0.90 extension, carry the current pose and start at 45 ms. The automatic has 70 ms lead. Use actual blade travel and accepted orders. Do not synthesize sound from video.

### Handbrake

**Screen.** In DF1–DF4 the right hand goes diagonally down and out, clears the short gear knob and reaches beyond the orange cylinder with curved fingers. Touch occurs after 234–267 ms and wrap takes another 100 ms. The elbow folds as the fist draws back. In DF1 the visible lower sleeve moves from about x 760 at f2045 to 745 at 2064 and 709 at 2074. DF2 shows a high thumb and slightly separated little finger. DF3 shows upper fingers easing while lower fingers stay wrapped. L winds across the crown and starts to unwind before R releases. R follows the lever outward briefly, opens, then gathers into a hook on the moving rim. DF4 visits the short knob first.

HY1 shows four fingers stacking around the cylinder and a high thumb crossing the index side. The sharp pulls occupy 120 and 160 ms in a single grasp. Thumb withdrawal precedes the visible group opening. Exact MCP order is obscured. Use middle and ring first, then index and little finger with the thumb sealing last as a pose choice. Avoid a star-shaped spread and an early closed fist. Use the on-screen order and relative acceleration. The long instructional holds are unsuitable as fixed input delays.

**Game.** The cap relative to wheel centre is (387.9, −84.5, −107.4) mm in film axes or (387.9, −126.0, +52.8) in wheel axes. Use the rig anchor for precise contact. The gripping axis is 72 mm below the cap, radius 15 mm. The pivot is 425 mm below the cap. A 12° throw brings the grip about 73 mm toward the driver. Blend from a rim standoff of 31 to 30 mm at the lever. The lever frame uses 40° yaw and 22° tilt as in `lever_hand.py::grip_frame`. Move the shoulder 12 mm right at full reach. Use +4° base swivel for the proposed lever solve, replacing the original −8° for this example.

| Travel | X mm | Y mm | N mm |
| --- | --- | --- | --- |
| 0 | 388.4 | -197.9 | 48.1 |
| 0.5 | 388.4 | -202.2 | 84.8 |
| 1 | 388.4 | -210.4 | 120.8 |

During `lever_reach` use the current rim patch until the web unhooks, then retain its departure basis. On return predict a legal moving rim destination. With q as lever weight use `Q = (1-q)*Qrim + q*Qlever + T*et + R*er + N*en`. Interpolate wrist frame by shortest-arc rotation and swivel by q. Use (1−q) times the arm-table shoulder offset, add the state forward/up offsets and q times the 12 mm right offset. Use the pull transform about the pivot for all planted lever points. The returning palm must gather as it approaches the moving rim.

Use raw progress `N_LP` outbound and `1-N_LP` inbound. The vehicle publishes `hand_lever = smoothstep(N_LP)`. Expose raw progress or invert the monotone cubic once. Do not ease twice. The approach takes 160 ms. The hand is wrapped at phase 0.93, around 149 ms. Published lever travel can start before reach phase 1. Apply that travel immediately with the hand already attached. Pull takes 70 ms, minimum dwell 100 ms, pressure relaxation reaches its pose target at 150 ms. A short tap under 200 ms gets a full cycle. Reset takes 70 ms and the hand returns over 200 ms. If the simulation cancels in transit, turn back from the live position. A partial hold starts reset from the actual grip. R remains unavailable until it has caught the rim again.

## Pose data

### Base arm

Sample by signed `u` with shape-preserving cubic Hermite interpolation (PCHIP). Add state deltas. Beta rotates the hand back from radial toward the driver. Gamma tilts wrist-to-knuckles toward the thumb tangent. These are orientation controls of `hand_target`. Swivel is the elbow plane about shoulder-to-wrist using the source IK sign convention. Inward is +X for L and −X for R. Forward and up are in film axes, added to the existing shoulder solution. Use 285/270 mm upper arm/forearm and distribute axial twist down the forearm. Recompute the wrist and elbow at the same phase. Do not delay a planted hand.

| u ° | Beta ° | Gamma ° | Swivel ° | Shoulder in mm | Forward mm | Up mm |
| --- | --- | --- | --- | --- | --- | --- |
| -85 | -18.4 | 18.6 | 30.3 | 2 | 3 | -1 |
| -75 | -19.3 | 24.4 | 28.1 | 1 | 2 | -1 |
| -65 | -18.8 | 30.6 | 25.6 | 1 | 2 | -1 |
| -55 | -16.6 | 36.6 | 22.3 | 0 | 1 | 0 |
| -45 | -12.7 | 40.9 | 13 | 0 | 1 | 0 |
| -25 | 0 | 45 | -5 | 0 | 0 | 0 |
| 0 | 15 | 45 | -25 | 0 | 0 | 0 |
| 25 | 30 | 45 | -45 | 0 | 0 | 0 |
| 45 | 42 | 45 | -45 | 0 | 0 | 0 |
| 65 | 54 | 45 | -45 | 0 | 0 | 0 |
| 80 | 61.8 | 43.7 | -45 | 0 | 5 | 0 |
| 95 | 66.4 | 40.4 | -45 | 2 | 17 | 1 |
| 110 | 70.1 | 37.1 | -45 | 4 | 28 | 1 |
| 120 | 71.8 | 34.7 | -45.1 | 5 | 34 | 1 |
| 130 | 71.6 | 31 | -45.7 | 6 | 38 | 1 |

### Finger library

Each long-finger triplet is MCP/PIP/DIP flexion in degrees from anatomical extension. Thumb is CMC opposition/MCP/IP. Use positive curl with mirrored bone axes, converting through the rest frames. Thumb opposition is a composite rig control. Calibrate `grip` and `lever` against the existing fitted fists. Use the differences as starting targets and constrain pads to the hardware. The videos do not measure any of these individual joint angles.

| Pose | Index | Middle | Ring | Little | Thumb |
| --- | --- | --- | --- | --- | --- |
| grip | 48/73/39 | 54/79/44 | 57/82/46 | 61/83/50 | 40/23/16 |
| loaded | 51/76/42 | 58/83/47 | 61/86/49 | 64/87/53 | 44/27/20 |
| soft | 41/62/34 | 49/72/41 | 53/76/43 | 57/78/46 | 33/18/11 |
| support | 35/53/28 | 44/66/37 | 50/73/41 | 55/77/44 | 28/15/9 |
| guide | 27/41/22 | 35/53/29 | 39/58/32 | 44/62/36 | 23/13/7 |
| peel | 28/42/23 | 48/72/39 | 54/77/44 | 57/79/47 | 23/13/7 |
| loose | 18/29/15 | 26/40/21 | 31/48/26 | 36/52/30 | 16/10/5 |
| cup | 13/22/12 | 17/27/14 | 21/32/17 | 25/38/21 | 12/8/4 |
| aim | 19/29/15 | 24/38/20 | 28/42/24 | 34/49/27 | 16/9/5 |
| hook | 31/50/26 | 46/70/38 | 50/74/42 | 48/69/37 | 25/14/9 |
| seat | 44/68/36 | 55/79/44 | 58/83/47 | 58/79/44 | 35/19/12 |
| bladeOut | 27/35/18 | 48/71/40 | 57/82/46 | 61/83/50 | 40/23/16 |
| bladeAt | 16/23/12 | 43/61/34 | 57/82/46 | 61/83/50 | 40/23/16 |
| bladeIn | 26/44/24 | 47/65/36 | 59/84/47 | 62/84/51 | 42/24/17 |
| leverPre | 15/23/11 | 18/26/13 | 21/30/16 | 26/36/19 | 16/9/5 |
| leverHook | 31/46/24 | 42/63/34 | 45/66/37 | 43/59/33 | 24/13/7 |
| lever | 51/73/41 | 57/80/46 | 60/83/48 | 62/85/50 | 42/26/19 |
| tug | 53/77/43 | 61/85/49 | 63/87/51 | 65/88/53 | 46/29/22 |
| leverOff | 40/58/32 | 53/74/42 | 55/77/44 | 56/78/45 | 20/12/7 |

### Phase curves

Each key references a complete finger pose. Expand the five triplets, then interpolate every scalar on its own time knots with PCHIP. Concatenate adjacent clips on one time axis with each shared endpoint only once. Give stationary outer boundaries zero slope. Keep the wheel and hardware velocities separate. When interrupting or joining dissimilar poses, match current posture and velocity with a short constrained blend. Avoid interpolating packed mesh positions between distant poses when a joint-space bake is possible.

`Open` is a normalized aperture cue. It never multiplies the already expanded joint angles a second time. `Δβ/γ` and `Δsw` are degrees. `T/R/N` are signed millimetres. `F/U` are additional shoulder millimetres. `Load` expresses a dimensionless support weight. `q` is material progress on the rim or lever weight on the lever path. `HW` is blade or lever travel, overridden by the published value. Zero elsewhere means this state makes no hardware request. A blank clock means a parameter-driven state.

| State | Nominal ms | Phase source |
| --- | --- | --- |
| hold | — | 0 relaxed grip, 1 firm grip. Sample by demand, no loop. |
| pull | — | normalized steering effort, read backward as load falls |
| slide | 240 | one slide, q spans signed relative angle, mirrored by signed target |
| solo_feed | 300 | L while R is away, pressure and web contact stay continuous. Fit signed feed to available travel. |
| release | 55 | start of free transfer, reserve other hand first |
| flight | 110 | free transfer, continue global q |
| land | 55 | finish q at first stable purchase |
| settle | 75 | fixed new material point, dissipate arm motion |
| paddle | 380 | DriverHands finger timer divided by 380 ms. Published blade amount overrides hardware. Use real reach for quick repeat. |
| lever_reach | 160 | raw N_LP outbound, q from departure to neutral lever, orientation via q |
| lever_pull | 70 | published handbrake travel, after load-bearing wrap |
| lever_hold | — | 0 at stop, 1 sustained, clamp at end |
| lever_reset | 70 | 1 minus published handbrake, interpolate from actual previous posture |
| lever_return | 200 | 1 minus raw N_LP inbound. q is lever weight, retarget the rim end. |

#### Holding and feeding

| State | Phase | Pose | Open | Δβ/γ | T/R/N | Δsw | F/U | Load | q | HW |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| hold | 0 | soft | 0.11 | 0/0 | 0/0/0 | 0 | 0/0 | 0.74 | 0 | 0 |
| hold | 0.5 | grip | 0 | 0/0 | 0/0/0 | 0 | 0/0 | 1 | 0 | 0 |
| hold | 1 | loaded | 0 | 1/0 | 0/0/0 | 1 | 2/0 | 1 | 0 | 0 |
| pull | 0 | grip | 0 | 0/0 | 0/0/0 | 0 | 0/0 | 1 | 0 | 0 |
| pull | 0.38 | grip | 0 | 1/-1 | 0/0/0 | 1 | 2/1 | 1 | 0 | 0 |
| pull | 1 | loaded | 0 | 3/-2 | 0/0/0 | 3 | 5/2 | 1 | 0 | 0 |
| slide | 0 | grip | 0 | 0/0 | 0/0/0 | 0 | 0/0 | 1 | 0 | 0 |
| slide | 0.14 | soft | 0.13 | 1/-1 | 0/0/0 | 1 | 1/0 | 0.72 | 0.035 | 0 |
| slide | 0.34 | guide | 0.38 | 3/-3 | 0/0/0 | 3 | 3/1 | 0.38 | 0.207 | 0 |
| slide | 0.58 | guide | 0.41 | 4/-3 | 0/0/0 | 4 | 4/1 | 0.35 | 0.55 | 0 |
| slide | 0.78 | hook | 0.24 | 2/-1 | 0/0/0 | 2 | 3/0 | 0.64 | 0.829 | 0 |
| slide | 0.92 | seat | 0.08 | 1/0 | 0/0/0 | 1 | 1/0 | 0.9 | 0.971 | 0 |
| slide | 1 | grip | 0 | 0/0 | 0/0/0 | 0 | 0/0 | 1 | 1 | 0 |
| solo_feed | 0 | grip | 0 | 0/0 | 0/0/0 | 0 | 0/0 | 1 | 0 | 0 |
| solo_feed | 0.14 | soft | 0.1 | 1/0 | 0/0/0 | 1 | 2/0 | 0.84 | 0.04 | 0 |
| solo_feed | 0.33 | support | 0.18 | 2/-1 | 0/0/0 | 2 | 3/1 | 0.76 | 0.3 | 0 |
| solo_feed | 0.52 | support | 0.2 | 2/-2 | 0/0/0 | 2 | 3/1 | 0.72 | 0.66 | 0 |
| solo_feed | 0.71 | support | 0.16 | 1/-1 | 0/0/0 | 1 | 2/1 | 0.8 | 0.92 | 0 |
| solo_feed | 0.87 | soft | 0.08 | 0/0 | 0/0/0 | 1 | 1/0 | 0.94 | 0.99 | 0 |
| solo_feed | 1 | grip | 0 | 0/0 | 0/0/0 | 0 | 0/0 | 1 | 1 | 0 |

#### Unloaded transfer

| State | Phase | Pose | Open | Δβ/γ | T/R/N | Δsw | F/U | Load | q | HW |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| release | 0 | grip | 0 | 0/0 | 0/0/0 | 0 | 0/0 | 1 | 0 | 0 |
| release | 0.38 | peel | 0.23 | 2/-1 | 0/0/0 | 1 | 1/0 | 0.64 | 0 | 0 |
| release | 0.72 | loose | 0.59 | 5/-3 | 0/1/1 | 3 | 3/1 | 0.17 | 0.008 | 0 |
| release | 1 | cup | 0.82 | 8/-5 | 0/4/5 | 5 | 4/2 | 0 | 0.05 | 0 |
| flight | 0 | cup | 0.82 | 8/-5 | 0/4/5 | 5 | 4/2 | 0 | 0.05 | 0 |
| flight | 0.24 | cup | 0.86 | 10/-6 | 0/8/12 | 7 | 6/3 | 0 | 0.24 | 0 |
| flight | 0.46 | cup | 0.84 | 11/-7 | 0/10/16 | 8 | 8/4 | 0 | 0.48 | 0 |
| flight | 0.68 | aim | 0.72 | 9/-5 | 0/9/14 | 7 | 7/4 | 0 | 0.72 | 0 |
| flight | 1 | aim | 0.63 | 6/-3 | 0/4/6 | 5 | 5/2 | 0 | 0.95 | 0 |
| land | 0 | aim | 0.63 | 6/-3 | 0/4/6 | 5 | 5/2 | 0 | 0.95 | 0 |
| land | 0.35 | guide | 0.43 | 4/-2 | 0/1/1 | 4 | 4/2 | 0.12 | 0.987 | 0 |
| land | 0.62 | hook | 0.23 | 2/-1 | 0/0/0 | 3 | 3/1 | 0.56 | 1 | 0 |
| land | 1 | seat | 0.07 | 1/0 | 0/0/0 | 2 | 2/1 | 0.88 | 1 | 0 |
| settle | 0 | seat | 0.07 | 1/0 | 0/0/0 | 2 | 2/1 | 0.88 | 1 | 0 |
| settle | 0.31 | loaded | 0 | -1/1 | 0/0/0 | -1 | 1/0 | 1 | 1 | 0 |
| settle | 0.68 | grip | 0 | -0.3/0.3 | 0/0/0 | -0.3 | 0/0 | 1 | 1 | 0 |
| settle | 1 | grip | 0 | 0/0 | 0/0/0 | 0 | 0/0 | 1 | 1 | 0 |

#### Shifting

| State | Phase | Pose | Open | Δβ/γ | T/R/N | Δsw | F/U | Load | q | HW |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| paddle | 0 | grip | 0 | 0/0 | 0/0/0 | 0 | 0/0 | 1 | 0 | 0 |
| paddle | 0.08421 | bladeOut | 0.04 | 1/-1 | 0/0/0 | 0 | 0/0 | 1 | 0 | 0 |
| paddle | 0.14474 | bladeAt | 0.07 | 2/-1 | 0/0/0 | 1 | 0/0 | 1 | 0 | 0 |
| paddle | 0.19737 | bladeIn | 0.06 | 2/-1 | 0/0/0 | 1 | 0/0 | 1 | 0 | 0.741 |
| paddle | 0.22368 | bladeIn | 0.05 | 2/-1 | 0/0/0 | 1 | 0/0 | 1 | 0 | 1 |
| paddle | 0.42105 | bladeIn | 0.05 | 2/-1 | 0/0/0 | 1 | 0/0 | 1 | 0 | 1 |
| paddle | 0.5 | bladeOut | 0.07 | 1/-1 | 0/0/0 | 1 | 0/0 | 1 | 0 | 0.352 |
| paddle | 0.55263 | bladeAt | 0.07 | 1/-1 | 0/0/0 | 1 | 0/0 | 1 | 0 | 0 |
| paddle | 0.76316 | bladeOut | 0.04 | 0/0 | 0/0/0 | 0 | 0/0 | 1 | 0 | 0 |
| paddle | 1 | grip | 0 | 0/0 | 0/0/0 | 0 | 0/0 | 1 | 0 | 0 |

#### Reaching, pulling and returning

| State | Phase | Pose | Open | Δβ/γ | T/R/N | Δsw | F/U | Load | q | HW |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lever_reach | 0 | grip | 0 | 0/0 | 0/0/0 | 0 | 0/0 | 1 | 0 | 0 |
| lever_reach | 0.12 | peel | 0.25 | 3/-2 | 0/0/0 | 4 | 2/0 | 0.53 | 0 | 0 |
| lever_reach | 0.3 | loose | 0.66 | 7/-4 | -6/9/15 | 11 | 7/2 | 0 | 0.19 | 0 |
| lever_reach | 0.5 | cup | 0.86 | 8/-4 | -10/12/24 | 12 | 16/2 | 0 | 0.45 | 0 |
| lever_reach | 0.7 | leverPre | 0.77 | 5/-2 | -9/7/17 | 6 | 24/-4 | 0 | 0.78 | 0 |
| lever_reach | 0.87 | leverHook | 0.34 | 2/-1 | -3/2/5 | 1 | 29/-10 | 0 | 0.953 | 0 |
| lever_reach | 0.93 | lever | 0 | 0/0 | 0/0/0 | 0 | 30/-12 | 0 | 1 | 0 |
| lever_reach | 1 | lever | 0 | 0/0 | 0/0/0 | 0 | 30/-12 | 0 | 1 | 0 |
| lever_pull | 0 | lever | 0 | 0/0 | 0/0/0 | 0 | 30/-12 | 0 | 1 | 0 |
| lever_pull | 0.5 | tug | 0 | 1/1 | 0/0/0 | -2 | 27/-11 | 0 | 1 | 0.5 |
| lever_pull | 1 | tug | 0 | 2/1 | 0/0/0 | -3 | 24/-10 | 0 | 1 | 1 |
| lever_hold | 0 | tug | 0 | 2/1 | 0/0/0 | -3 | 24/-10 | 0 | 1 | 1 |
| lever_hold | 0.4 | tug | 0 | 1/0 | 0/0/0 | -2 | 24/-10 | 0 | 1 | 1 |
| lever_hold | 1 | lever | 0 | 1/0 | 0/0/0 | -2 | 25/-10 | 0 | 1 | 1 |
| lever_reset | 0 | lever | 0 | 1/0 | 0/0/0 | -2 | 25/-10 | 0 | 1 | 1 |
| lever_reset | 0.62 | leverOff | 0.2 | 1/0 | 0/0/0 | -1 | 28/-11 | 0 | 1 | 0.38 |
| lever_reset | 1 | loose | 0.6 | 2/-1 | 0/0/0 | 0 | 30/-12 | 0 | 1 | 0 |
| lever_return | 0 | loose | 0.6 | 2/-1 | 0/0/0 | 0 | 30/-12 | 0 | 1 | 0 |
| lever_return | 0.16 | leverPre | 0.8 | 4/-3 | -6/3/9 | 2 | 29/-9 | 0 | 0.88 | 0 |
| lever_return | 0.38 | cup | 0.87 | 8/-5 | -12/10/20 | 5 | 22/-2 | 0 | 0.64 | 0 |
| lever_return | 0.6 | aim | 0.7 | 7/-4 | -11/10/18 | 6 | 12/3 | 0 | 0.44 | 0 |
| lever_return | 0.8 | guide | 0.45 | 4/-2 | -4/5/7 | 4 | 6/2 | 0 | 0.24 | 0 |
| lever_return | 0.92 | hook | 0.22 | 2/-1 | 0/0/0 | 3 | 3/1 | 0 | 0.07 | 0 |
| lever_return | 0.98 | seat | 0.11 | 1/0 | 0/0/0 | 2 | 2/1 | 0.62 | 0 | 0 |
| lever_return | 1 | seat | 0.07 | 1/0 | 0/0/0 | 2 | 2/1 | 0.88 | 0 | 0 |

**Worked L transfer.** At W = 0, g moves from +55° to −25°, so h runs −55° to +25° and the carrier covers 222 mm. R stays at h = 0. L index and thumb ease first, lower fingers follow. At 55 ms the hand is cupped. Peak offsets of +10 mm radial and +16 mm normal occur near 106 ms. From 165 ms it approaches the new patch. The carrier finishes its travel about 199 ms in, the seat is loaded by 220 ms and the forearm finishes settling by 295 ms. This is an authored example. C07 and C13 should use the planted variant instead. A collision solver can require more clearance or reject the free path.

## Footwork and body

### What the boots establish

In the Hyundai side view the exposed left pedal is a reference. The left boot advances with the centre brake while the right boot stays on the throttle side. Three observed brake advances take 360, 160 and 200 ms. Heel trim rolls and shifts less horizontally than the toe. WF01 builds gradually then moves distinctly over the last 160 ms. The toe eases slightly before full release. In WF02 and WF04 the farther toe rocks back. WF03 suggests reapplication. Shoe motion can overlap, but simultaneous positive brake pressure and engine torque cannot be read from these pictures.

DirtFish shows a three-pedal technique. L alternates between brake and clutch. R stays in the throttle lane. The whole left knee follows a clutch push more than a small accelerator movement. At f4597–4604 and f7018–7025 the shoe crosses about one pedal spacing, roughly 70 inset pixels, in 234 ms. The next push begins before lateral motion finishes. Do not sum the full durations. No clear right-foot heel-and-toe action is established.

### Game pedal solve

Use independent `pedal_gas` and `pedal_brake` as phase on [0,1], reversing on release. They already take 60 ms for full travel, or about 16.7 full strokes/s as a slew limit. Preserve simultaneous inputs. In reverse follow the published pedal assignment. The left clutch is static in this setup. Keep the rounded heel on the heel plate (radius 18 mm, plate Z 232 mm), solve the ball against the pad and then the knee with 444.7/452.6 mm segments. Interpolate poses with PCHIP and reproject to the actual face. Use orthonormal rotations for boots and shins.

The following values were calculated with `footwork.py`. Pad and sole are absolute angles to horizontal. Ankle and knee values are offsets in film axes from release. The fixed heel centre is compatible with movement of a visible patch on a rolling shoe. The near-zero gap is a sampled sole-model test. It does not verify a rendered mesh.

| Control | Travel | Pad ° | Sole ° | Ankle F/U mm | Knee right/F/U mm | Min gap mm |
| --- | --- | --- | --- | --- | --- | --- |
| gas_R | 0 | 64.5 | 61.4 | 0/0 | 0/0/0 | 0 |
| gas_R | 0.25 | 60 | 57.58 | 5.24/2.33 | -0.11/1.24/-2.44 | 0 |
| gas_R | 0.5 | 55.5 | 53.84 | 10.51/4.27 | -0.2/2.63/-5.26 | 0 |
| gas_R | 0.75 | 51 | 50.18 | 15.78/5.82 | -0.28/4.16/-8.42 | 0 |
| gas_R | 1 | 46.5 | 46.6 | 21.02/7.02 | -0.36/5.8/-11.89 | 0 |
| brake_L | 0 | 66 | 64.46 | 0/0 | 0/0/0 | 0 |
| brake_L | 0.25 | 63.75 | 62.54 | 2.55/1.35 | -0.21/0.48/-1.47 | 0 |
| brake_L | 0.5 | 61.5 | 60.64 | 5.11/2.6 | -0.41/0.99/-3.05 | 0 |
| brake_L | 0.75 | 59.25 | 58.76 | 7.68/3.76 | -0.6/1.53/-4.76 | 0 |
| brake_L | 1 | 57 | 56.9 | 10.26/4.82 | -0.78/2.11/-6.57 | 0 |

**Optional alternate rig.** The curves below are art-direction guesses for a new sliding-heel solve. They are excluded from the fixed-heel geometry above. Never add them on top of it. Positive ankle is plantarflexion relative to rest. Refit the leg and sole before use. The clutch row is intended only for an alternate three-pedal vehicle.

| Control | Travel | Ankle Δ° | Heel F/U mm | Knee F/in mm |
| --- | --- | --- | --- | --- |
| gas_R | 0 | 0 | 0/0 | 0/0 |
| gas_R | 0.25 | 2 | 0/0 | 1/0 |
| gas_R | 0.65 | 5 | 1/0 | 3/1 |
| gas_R | 1 | 8 | 2/0 | 5/1 |
| brake_L | 0 | 0 | 0/0 | 0/0 |
| brake_L | 0.25 | 1 | 1/0 | 2/0 |
| brake_L | 0.65 | 3 | 3/0 | 7/1 |
| brake_L | 1 | 5 | 5/0 | 12/2 |
| optional_clutch_L | 0 | 0 | 0/0 | 0/0 |
| optional_clutch_L | 0.35 | 2 | 5/1 | 10/0 |
| optional_clutch_L | 0.7 | 4 | 10/3 | 21/0 |
| optional_clutch_L | 1 | 6 | 16/5 | 32/0 |

### Shoulders, chest and helmet

In wet_01 the right wrist moves about two thirds of the projected rim diameter vertically while the chin and shoulder strap barely follow. In France and Sweden the elbows change height markedly. The helmet can turn independently. In DH01 the visible helmet rivet tracks the combined effects of yaw, translation, perspective and shake. A 600 × 338 preview gives these approximate pixels.

| DirtFish frame | Image x | Image y |
| --- | --- | --- |
| 4520 | 101 | 125 |
| 4560 | 92 | 117 |
| 4592 | 97 | 125 |
| 4604 | 94 | 143 |
| 4616 | 59 | 138 |
| 4632 | 55 | 123 |
| 4652 | 63 | 151 |
| 4688 | 105 | 146 |

Keep the pelvis and restrained back seated. Derive inertial lean from lateral acceleration. Mirror the response opposite signed acceleration, saturate at 1 g, and filter the thorax over 110 ms. The far shoulder may advance slightly. Limit that addition if the arm solve already uses the available reach. The head columns below summarize magnitudes already present in the live visual target. Do not add a second copy. Keep the existing spring and road look-ahead of 0.9 s clamped to 8–40 m, yaw gain 0.34 and total yaw limit ±28°. Avoid copying helmet-camera shake onto the arms.

| Absolute g | Thorax roll ° | Far shoulder F mm | Head lateral mm | Head roll ° |
| --- | --- | --- | --- | --- |
| 0 | 0 | 0 | 0 | 0 |
| 0.4 | 0.6 | 1 | 4.8 | 1.68 |
| 1 | 1.6 | 4 | 12 | 4.2 |

## Observation log

### Sources and method

Clips, watched only for timing and poses, nothing of them is in the game: M [DirtFish, Monte-Carlo test, helmet camera](https://www.youtube.com/watch?v=xLM0FqMVnAo), D [DirtFish, handbrake turn](https://www.youtube.com/watch?v=YQAH62XLqdk), W [WRC, how to drive a World Rally Car](https://www.youtube.com/watch?v=TqnZN1VxMKs), H [Hyundai Motorsport, handbrake secrets](https://www.youtube.com/watch?v=fJT-0G_G-gc), F [WRC, Loeb, France 2013](https://www.youtube.com/watch?v=NUauZ9UX7J8), B [WRC, Burns, Sweden 2001](https://www.youtube.com/watch?v=ZWdbiWK_M3s), O the reference film.

Frames are zero-based. Seconds mark the start of the listed frames. Elapsed ms = 1000 × (last − first) / fps. Windows include both endpoints. The main ms column gives context length. Contact, blade and pedal intervals use the more specific landmarks in each row. Windows overlap. The counts are observations and must not be summed as independent manoeuvres.

| Code | Local clip | Size | fps | Use |
| --- | --- | --- | --- | --- |
| M | `helmet_monte.mp4` | 1280×720 | 60000/1001 | Helmet view, main steering and shifting reference |
| D | `handbrake_dirtfish.mp4` | 1280×720 | 30000/1001 | Rear cockpit, lever, rim and pedal inset |
| W | `howto_wrc.mp4` | 1280×720 | 25/1 | Hyundai paddle and boots |
| H | `handbrake_hyundai.mp4` | 1280×720 | 25/1 | Vertical lever close-up |
| F | `loeb_france.mp4` | 854×480 | 25/1 | Side-on control returns |
| B | `burns_sweden.mp4` | 640×480 | 25/1 | Rear cockpit and crossings |

Selected sequences were visually inspected in frame order. The seven stream frame rates and zero start timestamps were checked with FFprobe. Only the owner file carries an audio stream. M steering was sampled every other decoded frame (29.97 observations/s) in the fast passages, with native checks on shift cues and a coarser six-frame step for the long road trace. D uses 29.97 fps, W/H/F/B use 25 and O uses 30. The log keeps legible landmarks. Ambiguous and occluded frames create gaps. F and B lack a consistently reliable stripe. Degree values from glove position alone would assume the very grip being tested.

- **M** uses the amber marker and manually placed/interpolated rim and dashboard guides. On the 832 × 326 proxy, crop 1280 × 500 from y = 220, use `atan2(stripe_x - hub_x, hub_y - stripe_y) - roll`. The centre sometimes falls below the image. Allow roughly ±6–12° and more near clipping. A position relative to the dashboard is only an estimate of mechanical zero.
- **D** uses the red stripe. Fit centre (460.65, 391.12) px, semiaxes 107.51 and 119.45 px, short axis 16.686° clockwise. Rotate to ellipse axes, divide by those radii, rotate back and take clockwise angle from the top. Unwrap through 180° using continuous spoke travel. Approximate errors are ±5–10° for the stripe and ±8–15° for a web picked on the rim. The lever log uses an independent rounded stripe pass. Slight differences in the two rate tables reflect those picks.
- **O** uses a tracked central bore, yellow marker and spoke-button check. Use `atan2((stripe_x-hub_x)/180, (hub_y-stripe_y)/205)` with native pixel coordinates. Allow roughly ±5–10°. All three methods estimate wheel rotation in the image.
- **Timing** is usually within one or two decoded samples for a visible change and three to five for gradual take-up. At 25 fps one frame is 40 ms. Display refresh, cuts and instructional slow motion preclude a universal time scale. No audio click measurement was possible in M or W. Foot axes have a rough 1–2° reading tolerance. Joint angles, depths, pressure and muscle effort remain inferred.

### Wheel angle over time

The following text traces give the shape and range of each measured run. Each series has its own vertical range from low to high. A dot marks a missing regular sample. D uses the dense exit tracks, with earlier drive readings in the handbrake table. The numeric frame, centre and marker data are in `evidence.monte.samples` and `evidence.dirtfish.samples`. No gaps were filled in rate calculations except for using visible endpoints across an interval.

| Track | Frames | Step | Range ° | Time → |
| --- | --- | --- | --- | --- |
| hairpin_opposite_catch | 2628–2656 | 2 | -73.6 … 72.2 | `▇▆▄▃▂▂···▁▂▄·▇█` |
| hairpin_second_correction | 2680–2716 | 2 | -26.7 … 78.1 | `█▅▃▂▁▁▃▄▅▆▆▇▇██████` |
| high_right_hand | 3208–3266 | 2 | -87.7 … 35.2 | `▃▂▂▁▁▁▁▁▁▁▁▁▁▂▂▂▂▂▂▃▃▃▄▅▇██▇▆▅` |
| return_to_center | 6312–6352 | 2 | -89.3 … 4.8 | `▁▂▂▃▄▄▅▆▆▇▇▇█████████` |
| fast_reversal | 7786–7848 | 2 | -100.8 … 76.9 | `▃▄▄▅▆▇▇████▇▇▆▅▅▅▄▃▂▂▁······▁▂▂▃` |
| road_corrections | 11210–11450 | 6 | -23.8 … 35.3 | `▃▁▂▄█▄▄▄▃▃▃▃▃▂▂▁▂▂▄▄▃▃▃▃▃▄▄▅▅▅▅▅▆▆▇▇▇▆▇▇▆` |
| D1 | 2090–2197 | 1 | -288.8 … 164.2 | `███▇▇·▆·▆▆▅▅▅▅▅▅▅▅▅▅▄▄▄▄▄▄▃·········▂▁▁▁▁▁▁▁▁▁▁▁▁▂·······▄▄▄▄▅▅▅···▆·▆▆·······▆▆▆▅▅▅▅▅▅········▅▅▅▅▅▅▅▅▅▅▅▅▅` |
| D2 | 3435–3477 | 1 | -84.3 … 125.7 | `█········▄▄▄▃▃▃▃▂▂▂▁▁······▁▁▂▂▂▂▃·▃▃▃▃▃▃▃▃` |
| D3 | 4638–4726 | 1 | -253.7 … 132.7 | `████▇▇▇▆▆▆▆▆▆▆▆▆▆▆▅▅▅▅▅▄▄▄▃·····▂▂▂▁▁▁▁▁▁▁▁▁▁▁▁▁······▁▁▂▂·······▄▄▄▅▅·▅▅▅▅▆▆▆▆▆▆▆▆▆▆▆▆▆▆` |
| D4 | 7102–7133 | 1 | 20 … 91.7 | `██▇▇▇▇▇▇▆▆▅▅▄▄▄▃▃▃▂▂▂▂▂▁▁▁▁▁▁▁▁▁` |

**Selected interval means.** CW positive. Entries across a hidden marker use endpoint displacement only. An interval average can conceal a hold, a reversal or a faster interior peak.

| Track | Frames | ms | Start ° | End ° | Mean °/s |
| --- | --- | --- | --- | --- | --- |
| hairpin_opposite_catch | 2628–2638 | 167 | 54.1 | -62.3 | -698 |
| hairpin_opposite_catch | 2646–2656 | 167 | -73.6 | 72.2 | 874 |
| hairpin_second_correction | 2680–2686 | 100 | 73.1 | -17.3 | -903 |
| hairpin_second_correction | 2688–2706 | 300 | -26.7 | 76 | 342 |
| high_right_hand | 3214–3230 | 267 | -84 | -85.6 | -6 |
| high_right_hand | 3250–3258 | 133 | -52.6 | 33 | 641 |
| return_to_center | 6312–6336 | 400 | -89.3 | -0.4 | 222 |
| return_to_center | 6336–6340 | 67 | -0.4 | 4.7 | 76 |
| fast_reversal | 7786–7802 | 267 | -44 | 76.9 | 453 |
| fast_reversal | 7802–7828 | 434 | 76.9 | -97.9 | -403 |
| fast_reversal | 7820–7828 | 133 | -27.5 | -97.9 | -527 |
| road_corrections | 11216–11234 | 300 | -23.8 | 35.3 | 197 |
| road_corrections | 11234–11246 | 200 | 35.3 | -1.3 | -183 |
| road_corrections | 11306–11324 | 300 | -18.2 | 3.9 | 74 |
| road_corrections | 11348–11384 | 601 | -5.7 | 13.8 | 32 |
| D1 | 2092–2098 | 200 | 142.4 | 14.4 | -639 |
| D1 | 2128–2132 | 133 | -272 | -288.1 | -121 |
| D1 | 2147–2153 | 200 | -117 | -30 | 435 |
| D3 | 4640–4649 | 300 | 120.9 | 18.5 | -341 |
| D3 | 4658–4664 | 200 | -28.8 | -119 | -451 |
| D3 | 4675–4685 | 334 | -248.1 | -253.4 | -16 |
| D4 | 7104–7129 | 834 | 84.5 | 20.8 | -76 |
| D4 | 7109–7116 | 234 | 77.9 | 48 | -128 |
| D2 | 3462–3474 | 400 | -77.3 | -16.7 | 151 |
| wet_01 | 115–127 | 400 | 35 | -48 | -207.5 |
| wet_01 | 127–149 | 733 | -48 | 41 | 121.4 |
| wet_01 | 118–124 | 200 | 28 | -35 | -315 |
| wet_02 | 427–439 | 400 | 31 | -44 | -187.5 |
| wet_02 | 445–465 | 667 | -42 | 53 | 142.5 |

### Steering and contact windows

There are 19 targeted contact windows, including 12 R and 7 L. Nine of these concern on-rim feeds, resets and steering catches (C07, C09, C10, C12, C13, C15, C16, C18, C19). C10 and C16 show two complete, well-resolved rim resets. The other windows show catches, controls, partial openings or feeding. Eight fully detached rim-to-rim regrips cannot be substantiated, and no complete airborne L transfer is certain. Cue lists give frame landmarks followed by successive intervals in ms. A named path refers to the web table below.

| ID · clip | s | Frames | ms | Role | Stripe ° or cue | Path or landmarks | Observation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C01 · M | 43.677–44.077 | 2618–2642 | 400 | R · catch after side control | +54 to -62 (2628–2638) | 2618 → 2624 → 2634 → 2642 · 100/167/133 ms | R thumb separates at 2618–2624, hand moves inboard past the silver knob, meets the right arc by 2634–2636 and rides up to about 1 by 2640–2642. L sweeps down out of view. First contact is partly hidden. |
| C02 · M | 44.178–44.444 | 2648–2664 | 267 | L · reappearing catch, uncertain gap | -54 to +72 (2648–2656) | 2648 → 2652 → 2656 → 2664 · 67/67/133 ms | R is high and then runs down. L thumb/web enters low at 2652, cups the upper left at 2654–2656 and carries across the crown by 2660. The lower crop hides whether L had completely separated. |
| C03 · M | 44.645–44.845 | 2676–2688 | 200 | R · countersteer catch, partial | +73 to -27 (2680–2688) | 2676 → 2680 → 2684 → 2688 · 67/67/67 ms | L returns from above the hub, fingers still curved. R emerges low on the right at 2680–2682, visibly wrapped by 2686. The stripe passes the centre during this exchange. The previous R release is below frame. |
| C04 · M | 82.015–82.516 | 4916–4946 | 500 | R · return and catch | stripe high right at 4930, left edge by 4936 | 4916 → 4924 → 4934 → 4942 → 4946 · 133/167/133/67 ms | Open R thumb at the secondary control. R comes in below the knob, contacts near 3 at 4934–4936 and passes the crown by 4942 while L drops away. No stationary pause to place the hand. |
| C05 · M | 103.270–103.870 | 6190–6226 | 601 | R · return and catch | stripe right to left, 6196–6208 | 6190 → 6204 → 6212 → 6218 → 6226 · 234/133/100/133 ms | L goes back over the crown with a C-shaped web. R is still off to the right at 6204, reaches the rim at 6210–6212 and takes it over the top at 6218–6222. Thumb projects along the inside with an open web. |
| C06 · M | 105.172–105.439 | 6304–6320 | 267 | R · peel towards control | -89 to -51 (6312–6320) | 6304 → 6310 → 6316 → 6320 · 100/100/67 ms | Thumb/web opens while moving down the right arc. R clears the edge by 6316, visible again on the knob at 6356. Do not label this as an airborne rim-to-rim transfer. |
| C07 · D | 69.803–70.103 | 2092–2101 | 300 | L · guided unwind | +142 to -9 | D1L | L moves from upper right over top to upper left. Hand azimuth changes by about -112 deg while the stripe moves -151. Allow feed through the web. R is still coming off the orange lever. |
| C08 · D | 70.304–70.537 | 2107–2114 | 234 | R · catch after lever | -43 to -107 | 2107 → 2109 → 2110 → 2114 · 67/33/133 ms | R is open alongside the right arc at 2107. Thumb comes inside and grip closes at 2109–2110. L passes low on the left and disappears. R continues upward without a pause. |
| C09 · D | 71.738–72.072 | 2150–2160 | 334 | L · open catch and guide | -74 to +10 | D1C | Open fingers rise from below at 2150–2152, hook by 2155 and settle near 9 by 2160. R is still taking the wheel down to its lower right. No visible start of L release. |
| C10 · D | 72.706–73.140 | 2179–2192 | 434 | R · rim reset | about -10 at finish | D1R | Thumb opens at 2180–2182. Web travels from near 5 to 2 along the arc, fastest around 2185–2188. Rewrap at 2190–2192. L holds near 9. Relatively stationary stripe. Clear change of purchase, no large visible gap. |
| C11 · D | 114.681–114.848 | 3437–3442 | 167 | R · low catch after lever | +125 at 3435, +14 at 3444 | 3437 → 3438 → 3440 → 3442 · 33/67/67 ms | R fingertips reach the lower right at 3438, close by 3440 and move up with the wheel. L still spans the crown when R arrives. |
| C12 · D | 114.781–115.249 | 3440–3454 | 467 | L · open guide | +14 to -75 (3444–3454) | D2L | L thumb separates around 3441–3443. Web moves over upper left and through 9 as R climbs. Fingers turn partly toward the camera. Contact is visible, amount of slip is uncertain. |
| C13 · D | 154.821–155.122 | 4640–4649 | 300 | L · guided unwind | +121 to +18 | D3L | L crosses back over top, with hand azimuth about +33 to -46. The stripe outruns it. R starts extending off the lever. Some of the difference may be projection. |
| C14 · D | 155.355–155.589 | 4656–4663 | 234 | R · catch after lever | -8 to -105 | 4656 → 4658 → 4659 → 4663 · 67/33/133 ms | R arrives with thumb inside at 4658 and wraps by 4659. R climbs while L descends. The wheel keeps rotating during the catch. |
| C15 · D | 156.957–157.224 | 4704–4712 | 267 | L · open catch and guide | -84 to -5 | D3C | L palm reappears below the rim, fingers separated on the inside through 4707. It closes near the left spoke by 4710–4712. R still carries the right arc down. |
| C16 · D | 157.424–157.691 | 4718–4726 | 267 | R · rim reset | -1 to -2 | D3R | R opens low at 4719, slides upward at 4720–4724 and closes at 4725–4726. L stays at the upper left. The cut removes any later settling. |
| C17 · D | 236.803–237.070 | 7097–7105 | 267 | R · catch after lever and shifter | +92 at 7102 | 7097 → 7100 → 7102 → 7105 · 100/67/100 ms | R returns from the short knob. Fingers meet the lower right by 7100, wrap by 7102. L is still near the top. This is the exit of DF4. |
| C18 · D | 115.515–115.916 | 3462–3474 | 400 | L · return with little displacement | -77 to -17 | D2C | L emerges at the lower left, rising from about -129 to -72 degrees as R comes down from the top. The thumb is visible inside by 3466 and fingers wrap beside the spoke by 3470. The residual is within picking error. No obvious hop. |
| C19 · D | 237.037–237.871 | 7104–7129 | 834 | R · short feed after catch | +85 to +21 | D4R | R thumb lifts beside the lower right arc. The glove stays low while the stripe starts back. Most of the relative change is around 7108–7114 (200 ms), then hand and rim move together. L remains at the crown and carries down the left arc. No air gap resolved. |

| ID · clip | s | Frames | ms | Role | Stripe ° or cue | Path or landmarks | Observation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| S01 · M | 53.620–54.354 | 3214–3258 | 734 | R · high hold | -84 to -86 then +33 | — | R rides the top arc next to the same button cluster through 3230. The wrist changes orientation as the forearm folds. From 3250 to 3258 L comes up on the opposite side. L contact during the high hold is hidden. |
| S02 · M | 102.369–102.669 | 6136–6154 | 300 | L · cross-body drive | stripe outside crop after entry | — | L climbs through 10, passes 12 near 6142 and travels down the far side. R is off to the side. A sleeve crossing the hub does not prove a release. |
| S03 · M | 105.305–105.972 | 6312–6352 | 667 | R · unwind | -89 to +5 to -2 | — | Rapid early return then shallow braking of the wheel. The apparent small overshoot is comparable with absolute angle error. No fixed hand overshoot can be extracted. |
| S04 · M | 129.896–130.597 | 7786–7828 | 701 | both · fast reversal | -44 to +77 to -98 | — | L goes over the upper left sector, rolls its knuckles toward the camera and descends as R comes up. R stays on the top arc through the next reversal. Neither a release at 66 nor a precise maximum is resolved. |
| S05 · M | 187.020–191.024 | 11210–11450 | 4004 | both · road corrections | -24 to +35, then -20 to +29 | — | Short sharp input and return followed by small corrections. R briefly leaves to the side around 11294. Treat the stripe as wheel motion only. |

**Consecutive web estimates.** Clockwise degrees from top in frame order at 29.97 fps. C and L suffixes refer to the left hand. R indicates a right-hand path. D4L is the support track during C19. Approximate positions are retained even where the hub or a finger occludes the exact web.

| Track | Frames | Azimuth ° |
| --- | --- | --- |
| D1L | 2092–2101 | 51 38 20 4 -14 -28 -40 -49 -56 -61 |
| D1C | 2150–2160 | -146 -136 -126 -117 -110 -104 -100 -96 -93 -90 -88 |
| D1R | 2179–2192 | 160 158 156 151 143 135 124 112 100 90 80 70 62 60 |
| D2L | 3440–3454 | 10 -2 -16 -27 -38 -50 -61 -70 -76 -86 -95 -104 -114 -125 -137 |
| D3L | 4640–4649 | 33 18 6 -8 -19 -28 -34 -40 -43 -46 |
| D3C | 4704–4712 | -129 -119 -109 -100 -88 -80 -72 -65 -60 |
| D3R | 4718–4726 | 154 152 147 138 126 113 101 93 89 |
| D2C | 3462–3474 | -129 -122 -114 -106 -98 -92 -85 -79 -75 -73 -72 -71 -72 |
| D4L | 7104–7129 | 12 12 10 9 7 5 1 -4 -9 -14 -18 -22 -25 -28 -31 -34 -38 -40 -42 -42 -44 -47 -49 -51 -51 -51 |
| D4R | 7104–7129 | 147 147 147 147 146 147 148 148 146 144 141 138 135 132 129 127 124 123 122 121 119 117 115 114 113 113 |

### Owner and archive cross-checks

| ID · clip | s | Frames | ms | Frame → angle or review frames | Observation |
| --- | --- | --- | --- | --- | --- |
| wet_01 · O | 3.833–4.967 | 115–149 | 1133 | 115→35° 118→28° 121→-2° 124→-35° 127→-48° 129→-48° 132→-37° 138→-24° 141→1° 149→41° | Fixed-grip reversal. Both gloves keep their relation to the red and blue spoke buttons. Right forearm goes from low to high and back. Right elbow lifts outward, then folds back below the camera crop. The shoulder harness and chin stay comparatively still. |
| wet_02 · O | 14.233–16.633 | 427–499 | 2400 | 427→31° 430→22° 434→-18° 439→-44° 445→-42° 451→-30° 454→-1° 459→26° 465→53° 469→53° 477→44° 485→8° 493→-22° 499→-26° | Two-handed turn, catch, and recovery. The right wrist rises to near the top as the left descends. After a short dwell the two hands reverse along the same rim arcs. No clear release or crossing. |
| france_01 · F | 10.800–11.760 | 270–294 | 960 | f 270 276 280 284 292 294 | Start sequence. R fingers loosen on the near upright lever, hand rises with the palm largely upright, then reaches forward, closing on the near rim by about f292-294. L hand partly occluded. |
| france_02 · F | 85.600–88.240 | 2140–2206 | 2640 | f 2140 2149 2155 2158 2167 2197 2200 2203 2206 | R follows the wheel down from near the crown. The palm opens away from the rim near f2155, then wraps the adjacent control. R moves independently of the wheel, then returns and curls onto the near rim by f2203. The opening at f2200 is especially helpful. |
| france_03 · F | 88.640–91.040 | 2216–2276 | 2400 | f 2216 2226 2238 2244 2250 2258 2264 2268 2276 | R moves down, L advances over the top. L forearm crosses toward the near side at f2242-2250, with R still low. The reversal is visible by f2262-2268. The helmet turns independently of the hands. No clear air gap at the L palm. |
| france_04 · F | 197.360–198.560 | 4934–4964 | 1200 | f 4934 4942 4946 4948 4952 4964 | R at the crown with elbow lifted. R drops sharply by f4942, rebounds by f4946, makes smaller corrections, and settles lower. The shoulder stays against the restraint. No clean hand release. |
| france_05 · F | 282.840–284.720 | 7071–7118 | 1880 | f 7071 7074 7078 7082 7090 7106 7110 7114 7117 7118 | R leaves the area beside the hub at about f7073-7075 and closes around the nearer upright control by f7078. The starting grip overlaps the other control in projection. L is on the upper rim and continues steering. R moves the control towards the body, lifts through f7107-7114 and settles low at the rim about f7117. Lever overlap obscures the exact instant of contact. |
| france_06 · F | 488.880–489.320 | 12222–12233 | 440 | f 12222 12225 12227 12228 12229 12230 12231 12233 | Clear R finger detail. The striped fingers open from the upright control at f12225-12227. Palm travels up and forward in f12228-12229, the back of the hand turns toward camera and fingers wrap the near rim at f12230-12231. L remains high on the far rim. |
| sweden_01 · B | 14.520–15.280 | 363–382 | 760 | f 363 367 369 373 375 378 380 382 | R moves outward away from the upper right rim, is visibly separated at f369-375 and returns to the right arc about f378-380. The object or purpose of this short reach is unclear. |
| sweden_02 · B | 24.200–26.080 | 605–652 | 1880 | f 605 610 614 616 619 621 637 639 642 644 650 652 | R follows the wheel down from near the top and disappears low. L comes over the top. R reappears at f616, reaches the center lever by f619-621, stays there through f637, opens at f638-640, and returns to the right rim by f642-644. The elbow rises with the renewed steering sweep toward f650. |
| sweden_03 · B | 93.360–94.720 | 2334–2368 | 1360 | f 2334 2338 2342 2352 2356 2358 2362 2368 | R sweeps from low right to the top by f2342, lingers high through f2352, then falls quickly by f2358. L is seen high near f2362. The elbow visibly rises and drops with the sweep. No verified release. |
| sweden_04 · B | 324.240–325.440 | 8106–8136 | 1200 | f 8106 8110 8114 8116 8121 8124 8128 8130 8136 | R starts high and moves down the right side, disappearing low by f8116. L reaches the top at f8116-8118 and upper right near f8121-8124. Motion reverses, R returns on the right at f8130 and reaches near the top by f8136. The two gloves seen near the top at different times belong to different arms. |
| sweden_05 · B | 326.880–327.920 | 8172–8198 | 1040 | f 8172 8175 8177 8179 8187 8190 8193 8196 8198 | L passes over the crown at f8175, down the right arc to the bottom around f8179-8187, then rises again at f8189-8193. R is low and partly hidden before it reappears on the right at f8194-8196. Contact during the overlap is unresolved. |

### Handbrake windows

Four driving sequences and one static demonstration. DF references with two digits in the foot log are separate IDs. The instructional side view f1098–1105 is excluded from driving counts. The H insert at f5399–5430 repeats f2592–2623 with a 2,807-frame offset in sampled comparisons. HY1 shows two pulls within one grasp.

| ID · clip | s | Frames | ms | Right hand | Left hand |
| --- | --- | --- | --- | --- | --- |
| DF1 · D | 67.868–70.404 | 2034–2110 | 2536 | Right hand drops diagonally from about 2 o’clock to the orange lever beyond the shorter shifter. Fingers open around the cap then curl. After a gradual take-up the closed hand moves inboard. Fingers fan out during reset (2094–2097), gather and hook the rim around 3 o’clock at 2109–2110. | From about 9 o’clock, across the crown to the lower right by 2075. Starts unwinding the wheel before the lever comes back. Left hand near 8 o’clock at right-hand catch. |
| DF2 · D | 112.479–114.781 | 3371–3440 | 2302 | Right index initially high on rim. Knuckles descend, fingers close over the top end of the lever. Thumb remains visible above the fist and little finger flares slightly around 3398–3402. Hand opens at 3425–3428 and takes the rim low, around 4–5 o’clock. | Left starts near 9, crosses the top and reaches the lower right at 3400. Already returning toward the crown at release. Left fingers relax as the right hand catches and both hands follow the unwind. |
| DF3 · D | 153.086–155.455 | 4588–4659 | 2369 | Wheel is already turning as the right hand peels off at about 3 o’clock. Fingers momentarily spread beyond the lever at 4596, then close. Thumb and index silhouette open above the other curled fingers at 4614–4625. Fingers straighten across the returning handle at 4647–4651. Grip resumes around 3 o’clock. | Left starts near 10, guides the wheel over the top to the right by 4620, then back through 11 at 4645 and 9 at 4657. Right hand comes up the rim as the left hand moves down. |
| DF4 · D | 234.000–236.970 | 7013–7102 | 2970 | Right hand crosses to the orange grip and closes, thumb high. Unfurls at 7071–7073, passing left directly to the short red-topped gear knob by 7078. The knob moves with the hand, then is uncovered at 7097–7098. The hand finally returns low on the right rim. No gear number inferred. | Left sweeps from the upper left to 3 o’clock by 7042–7045, then back toward the upper left by 7073. It stays on the wheel through the shift and turns it clockwise again as the right returns. |
| HY1 · H | 103.320–106.840 | 2583–2671 | 3520 | Static cockpit insert. Open fingers pass the visible edge of the red cylinder, four fingers curl into a stack and the thumb rests high across the index side. The hand and lever pulse twice without losing the wrap. The thumb opens away, fingers extend and the entire hand lifts clear. The wheel catch is out of view. | No measurable wheel steering in this insert. |

**Driving phase durations in ms.** Touch is the first visible overlap. Wrap ends at a formed grip. Gradual take-up and main pull are separated using the exposed sleeve under the fist. Hold allows small movements. The last DF4 interval includes the shifter.

| ID | Reach | Wrap | Take-up | Pull | Hold | Reset | Reset end to grip | Rim touch / grip f |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DF1 | 267 | 100 | 634 | 334 | 567 | 200 | 434 | 2109/2110 |
| DF2 | 267 | 100 | 367 | 400 | 567 | 167 | 434 | 3438/3440 |
| DF3 | 234 | 100 | 300 | 567 | 634 | 200 | 334 | 4658/4659 |
| DF4 | 234 | 100 | 467 | 467 | 601 | 133 | 968 | 7100/7102 |

| ID | Exact frame boundaries in phase order | Stripe f → ° | Mean °/s by frame span |
| --- | --- | --- | --- |
| DF1 | 2034 → 2042 → 2045 → 2064 → 2074 → 2091 → 2097 → 2110 | 2034→-11 2042→-4 2045→-2 2050→12 2053→37 2061→137 2065→172 2075→218 2083→215 2092→143 2094→102 2098→14 2102→-13 2105→-30 2108→-50 2112→-84 | 2053–2061 → 375 · 2092–2098 → -644 |
| DF2 | 3371 → 3379 → 3382 → 3393 → 3405 → 3422 → 3427 → 3440 | 3371→-19 3379→-10 3382→-3 3388→38 3390→64 3394→145 3399→203 3400→206 3405→202 3422→153 3427→140 3435→125 3444→14 | 3390–3394 → 607 · 3435–3444 → -370 |
| DF3 | 4588 → 4595 → 4598 → 4607 → 4624 → 4643 → 4649 → 4659 | 4588→14 4595→27 4598→32 4606→54 4609→70 4614→144 4620→192 4625→187 4635→143 4640→121 4643→77 4649→18 4658→-29 4662→-90 | 4609–4614 → 444 · 4640–4649 → -343 |
| DF4 | 7013 → 7020 → 7023 → 7037 → 7051 → 7069 → 7073 → 7078 → 7097 → 7102 | 7013→10 7020→13 7023→15 7033→38 7035→62 7039→137 7042→180 7048→176 7055→151 7068→66 7073→43 7078→43 7102→92 | 7035–7039 → 562 · 7055–7068 → -196 |

DF4 splits the final trip into 167 ms to the shifter, 634 ms on it and 167 ms to the rim. Rounding individual intervals may differ from the whole by a millisecond. HY1 has overlapping opening and reset windows and some unclassified frames.

| HY1 phase | Frames | ms |
| --- | --- | --- |
| visible approach | 2583–2590 | 280 |
| wrap | 2590–2596 | 240 |
| take up | 2596–2604 | 320 |
| brief pause | 2604–2607 | 120 |
| pull 1 | 2607–2610 | 120 |
| rebound and return | 2610–2633 | 920 |
| pull 2 | 2635–2639 | 160 |
| near peak 2 | 2639–2641 | 80 |
| partial hold | 2642–2650 | 320 |
| reset 2 | 2650–2665 | 600 |
| opening and departure | 2663–2671 | 320 |

### Shift windows

P01–P04 and P06 show five right-side blade excursions in profile. The interval through the first rest frame gives the pulse length. P05 and P07 independently show two changes of numeral with hand motion. M01–M07 show seven further indicated changes on a sequential lever. Those two dashboard views and seven lever observations establish a displayed gear change. Time to a readable numeral includes display and occlusion delays.

| ID · clip | s | Frames | ms | Blade or display | Observation |
| --- | --- | --- | --- | --- | --- |
| P01 · W | 102.720–103.320 | 2568–2583 | 600 | 2575–2578 → rest 2579 · 160 ms | The right hand approaches from off the rim with fingers open. They reach across the blade at 2573–2574, fold as the tip moves toward the wheel at 2575–2578, then open and leave by 2582. The far hand stays on the wheel. An isolated reach, unsuitable for a continuous two-hand grip. Far hand steering, no large sweep during the stroke. |
| P02 · W | 117.880–119.040 | 2947–2976 | 1160 | 2964–2967 → rest 2968 · 160 ms | Two dark finger pads below the white-marked upper digit straighten past the edge at 2953–2962. The group flexes at 2964–2967, opens again at 2968–2970 and closes on the rim by 2974. Likely middle and ring fingers reaching, contact force hidden. The palm remains near the rim. Right glove moves up the rim as steering continues. |
| P03 · W | 143.400–143.880 | 3585–3597 | 480 | 3590–3593 → rest 3594 · 160 ms | The right glove approaches with its white-marked upper digit extended. Fingers pass over the edge at 3589, then curl at 3590–3593 as the blade tips inward. By 3596 the full hand lifts clear. The far hand remains on the wheel. Small adjustments, left hand keeps steering. |
| P04 · W | 144.720–145.440 | 3618–3636 | 720 | 3627–3630 → rest 3631 · 160 ms | The right hand is back on the wheel. Blue pads extend past the edge beneath the white patch at 3623–3626. Fingers draw in with the paddle at 3627–3630 and reopen at 3631–3633. The opposite hand stays wrapped. The next camera angle shows 5, with no uninterrupted view of the previous numeral. Near steady with small corrections. |
| P05 · W | 146.960–147.720 | 3674–3693 | 760 | 5 → 6 by f3688 | 5 to 6. Red LEDs illuminate at 3675–3683. The white-marked upper digit on the right, probably the index, reaches outside the rim through 3680, flexes inward at 3681–3684, reopens at 3685–3688 and settles by 3691. The paddle edge dips behind the rim and returns. Thumb base and palm stay seated. Other fingertip contacts are occluded. Both hands near 9 and 3, small steering correction throughout. |
| P06 · W | 152.360–152.760 | 3809–3819 | 400 | 3813–3815 → rest 3816 · 120 ms | The right glove remains wrapped near the wheel. The tip moves away from the rim at 3813–3815 and recovers by 3816. This is the opposite motion to P01–P04. A push is likely. The exact finger and gear direction cannot be read. Small hand movement along the rim while both hands steer. |
| P07 · W | 159.840–160.520 | 3996–4013 | 680 | 4 → 5 by f4003 | 4 to 5. The shot begins with both hands on the rim. A small right fingertip motion appears behind the right arc at 3998–4002. The thumb and palm remain seated. The numeral is partially covered at 4001–4002 and clear by 4003. The precise finger and full blade path are obscured. Mild left steering angle, small corrections, no hand transfer. |
| M01 · M | 9.092–10.060 | 545–603 | 968 | 1 → 2 by f601 · knob 557–596 · 651 ms | Right fingers open off the rim around 549, wrap the knob early and wait. The hand and knob move down toward the driver around 584–592. The knob reappears at 596. The left hand holds a small left offset. Right regrip is below the crop.  |
| M02 · M | 10.811–11.428 | 648–685 | 617 | 2 → 3 by f677 · knob 657–672 · 250 ms | The right hand comes in from below/right, closes on the knob by 659, pulls toward the driver, opens at 670–674 and wraps the lower right rim by 683. The left glove stays near 9 o’clock as the stripe shifts slightly right.  |
| M03 · M | 11.962–12.646 | 717–758 | 684 | 3 → 4 by f751 · knob 725–746 · 350 ms | The right hand opens from the rim at 719–722, encircles the silver knob at 725–729, draws it back at 735–742 and lets go. The left hand alone steers through a slight clockwise offset.  |
| M04 · M | 13.680–14.348 | 820–860 | 667 | 4 → 5 by f856 · knob 830–850 · 334 ms | Right fingers extend at 824–828, close around the knob, draw it down toward the driver at 838–845 and part at 846–851. The left glove stays planted, stripe just clockwise of vertical.  |
| M05 · M | 17.267–18.201 | 1035–1091 | 934 | 5 → 4 by f1089 · knob 1044–1061 · 284 ms | The right hand reaches from below, pushes the knob forward/up in the image around 1047–1055, opens and withdraws by 1064. Left hand turns the rim, then eases it back. Colored flashes precede the unobscured 4.  |
| M06 · M | 20.354–21.021 | 1220–1260 | 667 | 4 → 5 by f1253 · knob 1234–1249 · 250 ms | Right glove leaves the rim and reaches to the far right as the left unwinds steering through center. Only part of the knob and glove remains in frame. The 5 is clear by 1253. Individual fingers cannot be isolated.  |
| M07 · M | 26.610–27.611 | 1595–1655 | 1001 | 5 → 4 by f1652 · knob 1605–1621 · 267 ms | The right glove leaves the rim, pushes the silver knob forward around 1607–1615 and opens at 1617–1621. The left glove steers while the stripe returns toward center and then goes clockwise. The 4 becomes unambiguous after a green and yellow flash.  |

P02 blade tip relative to wheel crown moves about (−12, +10) px from f2959 to f2965, returning within roughly one pixel by f2968. P06 moves (+13, −11) px from f3811 to f3813. This sign reversal is consistent with a push. Both use 1280 × 720 image axes. It does not establish which gear was selected.

### Feet and body windows

Five centre-brake applications and six clutch advances can be distinguished. The three throttle-like advances are less certain. WF00 starts in an existing position and the head windows are excluded from the count. Inset assignments rely on toe alignment and which perforated pad remains exposed. Eyelet changes are image-y ranges relative to the other visible pedal.

| ID · clip | s | Frames | ms | Action | Observation | Confidence |
| --- | --- | --- | --- | --- | --- | --- |
| WF00 · W | 91.600–94.000 | 2290–2350 | 2400 | left held position | The left boot already covers the leftmost pedal. The orange heel stays near the floor strip, the right boot is partly hidden. No complete stroke observed. Do not count this as a fresh pedal application.  | high for pose only |
| WF01 · W | 106.120–106.480 | 2653–2662 | 360 | left brake application | The left forefoot and centre pad drive left and down in projection as the outside heel rolls forward and up. Most of the toe movement occurs from f2658 to f2662. The right toe simultaneously withdraws from sight behind the shin. A partial rebound follows, then a long taper through f2730. The leftmost pedal stays clear. follow f 2663/2730 | high for pedal direction, approximate timing |
| WF02 · W | 120.480–120.640 | 3012–3016 | 160 | left brake application | In this tighter shot the left toe and pad start a small quick squeeze as the right boot rocks back. The right shoe comes upright and exposes more hardware between the boots. The left heel moves less than the toe in x. Camera shake and glare make the subsequent hold hard to measure. follow f 3017/3026 | high for pedal direction, approximate timing |
| WH01 · W | 125.560–129.400 | 3139–3235 | 3840 |  head and torso | In a separate camera shot the helmet and mic move down with the seat edge around f3151. From f3187 through f3205 the chin lifts and the helmet turns slightly relative to the shoulder straps. It settles again by f3223. The torso remains braced. No pedal view is simultaneous.  | qualitative, includes camera motion |
| WF03 · W | 135.520–136.840 | 3388–3421 | 1320 | right probable throttle reapplication | The rear boot rocks forward while the foreground left toes recede from a braking pose. The right upper-toe detail shifts by about (-24,+19) px relative to the exposed clutch edge. The rear heel is obscured. The movement reverses as the next brake application starts.  | medium, shoe motion only |
| WF04 · W | 137.160–137.360 | 3429–3434 | 200 | left brake application | Left boot pushes the centre pedal while the right toe rocks back up. Heel trim remains low near the floor, but the heel patch slides and rolls with the shin. The pad stays near its new position through f3441 before the cut. follow f 3435/3441 | high for pedal direction, approximate timing |
| DF01 · D | 66.266–67.201 | 1986–2014 | 934 | left clutch application | Left boot already poised above the left pedal. The upper moves away in depth, the ankle and trouser cuff follow, and the knee moves forward. The centre brake is clear throughout. Right boot stays in the throttle lane and rocks back slightly. The left foot stays extended through at least f2088, then retracts by about f2148. L Δy px -58/-64 · R Δy px 5/6 · held to f2088 | medium-high for foot trajectory and assignment, pressure unknown |
| DF02 · D | 111.511–112.145 | 3342–3361 | 634 | left clutch application | The left boot leaves the brake region from f3334. The centre pedal reappears at f3337-3339. The foot is aligned over the clutch by f3342, then pushes progressively deeper, fastest at f3356-3360. The ankle advances and left knee extends. Brake stays uncovered while the right foot remains over the accelerator. transfer f 3334/3342 · return f 3426/3464 · held to f3425 | medium-high for foot trajectory and assignment, pressure unknown |
| DF03 · D | 114.047–115.249 | 3418–3454 | 1201 | right probable throttle reapplication | Two right lace eyelets move up the inset by about 11-14 px relative to the exposed centre brake while the left foot is still extended, then returning from the clutch. The right boot does not cross to the centre. The heel sole is hidden. R Δy px -11/-14 | medium, shoe motion only |
| DH01 · D | 150.817–156.423 | 4520–4688 | 5606 |  head and torso | The helmet turns as the left arm winds the wheel and the right hand reaches away. The helmet side rivet moves down, then left as more of the name becomes visible, then across to the right during the steering correction. The torso stays seated. Shoulder motion is smaller than the forearm sweep. Eye direction is hidden.  | qualitative pose, approximate image coordinates |
| DF04 · D | 151.218–152.152 | 4532–4560 | 934 | left brake application | The left ankle advances over the centre pedal and the knee follows slightly right. The leftmost clutch pad is exposed. Right lace features move in the opposite vertical direction, consistent with easing off the gas. Left boot holds through about f4596. L Δy px -28/-31 · R Δy px 5/11 · held to f4596 | medium-high for foot trajectory and assignment, pressure unknown |
| DF05 · D | 153.553–153.820 | 4602–4610 | 267 | left clutch application | The left knee moves out with a fast lateral transfer, sweeping both toe and heel left. The brake is visible again by f4602. The shoe advances over the clutch and settles by f4610. The right hand reaches the lever during the transfer, pulls during the clutch hold, and opens by f4652. The right foot stays on its own side. transfer f 4597/4604 · return f 4647/4692 · held to f4646 | medium-high for foot trajectory and assignment, pressure unknown |
| DF06 · D | 154.755–155.956 | 4638–4674 | 1201 | right probable throttle reapplication | The right instep moves forward while the left boot is still deep on the clutch. Much of this motion overlaps the gradual left-foot return. The hand releases the lever in the same interval. No pedal pressure or heel contact is visible. R Δy px -13/-16 | medium, shoe motion only |
| DF07 · D | 225.826–226.359 | 6768–6784 | 534 | left clutch application | After the left shoe retracts, it pushes forward again. The left toe goes deeper, the ankle and knee follow, and the centre pedal stays exposed. The right ankle rocks back. After a brief hold the left shoe retracts, sweeps right from roughly f6816 to f6831 and covers the centre pedal. L Δy px -47/-53 · R Δy px 10/12 · transfer f 6816/6831 · return f 6789/6816 | medium-high for foot trajectory and assignment, pressure unknown |
| DF08 · D | 231.631–232.566 | 6942–6970 | 934 | left brake application | The left foot presses farther into the centre position, with little sideways travel. The clutch pad stays clear. The right ankle rocks back, then stays nearly steady. Left knee is forward until the hand moves toward the lever. L Δy px -26/-22 · R Δy px 7/8 · held to f7017 | medium-high for foot trajectory and assignment, pressure unknown |
| DF09 · D | 234.334–234.534 | 7023–7029 | 200 | left clutch application | The left toe and heel sweep left together from the centre, with strong blur at f7020-7023. The centre brake reappears and the foot pushes deeper on the clutch as the right hand takes the lever. The left knee extends and stays forward while the right toe remains over the gas. Clutch recovery overlaps the hand leaving the lever. transfer f 7018/7025 · return f 7077/7107 · held to f7076 | medium-high for foot trajectory and assignment, pressure unknown |
| DF10 · D | 238.105–239.005 | 7136–7163 | 901 | left clutch application | A fresh clutch stroke after the left foot has returned. Right hand goes to the short gear knob. The left knee advances visibly and the cuff follows the boot. Right eyelets move back. The centre pedal stays clear. Recovery starts around f7177 and the file ends before a complete return. L Δy px -67/-71 · R Δy px 11/14 | medium-high for foot trajectory and assignment, pressure unknown |

**WRC tracking.** Native Δx/Δy in pixels, positive right/down after correction against a visible clutch feature. The axis joins the heel patch to the toe logo. WF02 has a tighter crop. Neither projected rotation nor image translation directly gives anatomical ankle motion.

| ID | Toe | Heel | Centre pad | Projected axis Δ° |
| --- | --- | --- | --- | --- |
| WF01 | -37/5 | -20/-20 | -14/19 | -4 |
| WF02 | -15/5 | -10/-3 | -9/12 | -0.9 |
| WF04 | -23/2 | -10/-12 | -11/13 | -2.7 |

## Verification

### What was compared

The JSON was read back to generate Matplotlib angle traces, normalized carrier paths, a wheel-plane diagram, a depth diagram and a separate L unwind comparison. The review used consecutive D f2179–2192 and f4718–4726, the left-hand returns at f2092–2101 and f4640–4649, DF1 f2034–2110 and H f2583–2671. The plots contain numerical reconstructions only. The table gives the corresponding comparisons without copying video imagery.

For C10 and C16 normalize web azimuth between first and last samples. Compare it to `slide.q` on normalized time. For DF1 project the marked back of the hand onto its start-to-end chord in source pixels. Compare f2034–2045 with `lever_reach.q` and f2098–2110 with `1 - lever_return.q`. For HY1 compare the horizontal red-sleeve excursion f2607–2610 with the game's smoothstep. Errors are fractions of the excursion. They assess timing shape only, without camera calibration. Endpoints are fixed and these are in-sample fits.

| Reference | Picks | Initial RMS | Revised RMS | Revised max abs |
| --- | --- | --- | --- | --- |
| D1R | 14 | 0.0203 | 0.0081 | 0.0162 |
| D3R | 9 | 0.0086 | 0.0096 | 0.0232 |
| DF1 | 5 | 0.0596 | 0.0026 | 0.0052 |
| DF1_return | 5 | 0.0992 | 0.0053 | 0.0109 |
| HY1 | 4 | — | 0.0333 | 0.0661 |

The first reach led the fist by about 10% of the projected path at mid-approach. The first return was almost finished at phase 0.83 while the filmed hand still had about a fifth to go. The revised reach keeps the initial web planted longer, puts q at 0.45 halfway, then secures the grip by 0.93. The return leaves 24% lever weight at phase 0.80. The revised rim slide reduces the C10 lead and gives a small increase in C16 residual. This difference is below the hand-picking precision. A small fitted error on five points does not imply millimetre accuracy.

For the left-hand test use the measured stripe at each common frame, the observed end offsets and the proposed `solo_feed.q`. A rigid lock would end about 39° and 23° past the measured web respectively. The fitted endpoint offsets serve only as references. Actual game spoke sectors must be tested independently.

| Path | Frames | Model web ° | RMS ° | Max abs ° |
| --- | --- | --- | --- | --- |
| D1L | 2092 2093 2094 2096 2098 2099 2100 2101 | 51 33.9 15 -21.6 -42.3 -49.5 -55.4 -61 | 3.64 | 7.62 |
| D3L | 4640 4641 4642 4643 4644 4645 4646 4647 4648 4649 | 33 21.1 8 -3.8 -15.5 -24.5 -32.6 -39 -44 -46 | 2.45 | 4.25 |

### Geometry tests

**Legacy contact.** Raw `car/build/car/keys.npz` glove points were transformed from film space to the steering basis, interpolated as in the original hop shader before packing and tested against the analytic tube. At fixed h the test varies lift independently to isolate its effect. The counts below describe sampled vertices. They cannot establish contact area or screen visibility. No lever or index delta was active.

| h ° | L vertices inside by >2 mm at full lift | R vertices inside by >2 mm at full lift |
| --- | --- | --- |
| -70 | 2325 | 250 |
| -60 | 2148 | 226 |
| 0 | 220 | 223 |
| 60 | 206 | 2171 |
| 70 | 270 | 2350 |

| L −60° lift | Min gap mm | Vertices inside by >2 mm |
| --- | --- | --- |
| 0 | -0.1 | 0 |
| 0.1 | -3.1 | 457 |
| 0.2 | -7.3 | 1118 |
| 0.3 | -12.4 | 1307 |
| 0.4 | -15.7 | 1372 |
| 0.55 | -15.7 | 1537 |
| 0.7 | -15.9 | 2096 |
| 0.85 | -15.8 | 2273 |
| 1 | -15.6 | 2148 |

A separate constructed 200 ms L path runs h from −60° to +25° on a stationary wheel with the old smoothstep and sine lift. It also produces interference while changing angles. The worst sampled count is 1,466 at 60 ms. The input is synthetic.

| Time ms | h ° | Lift | Min gap mm | Vertices inside by >2 mm |
| --- | --- | --- | --- | --- |
| 0 | -60 | 0 | -0.07 | 0 |
| 20 | -57.62 | 0.309 | -12.63 | 1274 |
| 40 | -51.16 | 0.588 | -15.61 | 1273 |
| 60 | -41.64 | 0.809 | -15.72 | 1466 |
| 80 | -30.08 | 0.951 | -15.59 | 1218 |
| 100 | -17.5 | 1 | -14.57 | 741 |
| 120 | -4.92 | 0.951 | -13.62 | 262 |
| 140 | 6.64 | 0.809 | -14.99 | 143 |
| 160 | 16.16 | 0.588 | -13.25 | 78 |
| 180 | 22.62 | 0.309 | -5.24 | 60 |
| 200 | 25 | 0 | -0.02 | 0 |

### Second shader check

The later car worktree sends `lift` from `_hands`. The shader opens the hand over lift 0–0.45, then mixes an optional whole-arm off-rim pose over 0.25–1. The off-rim rows are spaced by 20° between −70° and +70°. The inspected `lever_hand.py::lifted` specifies +18 mm radial, +36 mm normal, 4 mm extra palm standoff and 7° more elbow swivel. These are properties of that bake, distinct from the motion proposed above.

For ordinary grip transfer this removes the original additive translation. The opening still depends on the same symmetric signal in both directions. A 0.35 peak when L is alone still selects a mostly open pose. With populated rows the blend is about 12% closed, 83% open and 5% lifted. Without rows it is about 13% closed, 87% open. Thus a separate supported opening remains important even if the hop has been replaced. Keep the web and lower-finger curl independent of the arm travel.

The additional test used `keys.npz`. It contains no off-rim rows. This models the no-row fallback. The first quarter of lift also applies to the populated path because the off-rim weight is zero there. The same constructed −60° to +25° L movement was sampled every 5 ms. Actual runtime asset selection remains unverified.

| Variant | Time of largest count ms | h ° | Lift | Min gap at that time mm | Vertices inside by >2 mm |
| --- | --- | --- | --- | --- | --- |
| L_ordinary | 15 | -58.64 | 0.2334 | -6.02 | 214 |
| L_solo | 40 | -53.7 | 0.175 | -4.39 | 159 |
| R_ordinary | 15 | 58.64 | 0.2334 | -5.85 | 208 |

| Fixed L −60° lift | Min gap mm | Vertices inside by >2 mm |
| --- | --- | --- |
| 0 | -0.07 | 0 |
| 0.15 | -4.22 | 164 |
| 0.25 | -6.42 | 227 |
| 0.35 | -4.7 | 192 |
| 0.45 | -4.78 | 160 |
| 0.6 | -4.78 | 160 |
| 0.75 | -4.78 | 160 |
| 0.9 | -4.78 | 160 |
| 1 | -4.78 | 160 |

At lift 0.25 there is no whole-arm contribution yet. Residual interference here points directly to the opening interpolation. Validate intermediate thumb and fingertip paths even with a completely clear final raised pose.

**Original arm solve.** Static extrapolations beyond ±70° explain why raising a limit alone is unsafe. Bend is zero at a straight elbow. Axis mismatch is the angle between the forearm and hand direction. It combines several wrist motions.

| L h ° | Bend ° | Axis mismatch ° | Wrist target miss mm |
| --- | --- | --- | --- |
| -95 | 5.1 | 84.7 | 29 |
| -70 | 30 | 60.8 | 0 |
| 0 | 61 | 30.8 | 0 |
| 70 | 33 | 27.1 | 0 |
| 95 | 5.1 | 48.6 | 3.5 |
| 130 | 5.1 | 67.9 | 36.9 |

**Revised arm solve.** Sampled the interpolated L base at every integer degree from −85° to +130° inclusive, 216 samples. Reach was 477.57–538.19 mm, axis mismatch 24.24–33.64°, bend 28.29–61.28°. Example elbow coordinates are absolute film-space millimetres. These numbers are rig calculations.

| L h ° | Reach mm | Axis mismatch ° | Bend ° | Elbow X/Y/Z mm |
| --- | --- | --- | --- | --- |
| -65 | 505.5 | 33.3 | 48.8 | -511.6/306.7/696.4 |
| 0 | 478.3 | 30.8 | 61 | -656.9/368.5/783.9 |
| 65 | 527 | 25.3 | 36.6 | -585.4/420.7/913.6 |
| 95 | 537.6 | 29.6 | 28.8 | -530.3/436.6/926.8 |
| 120 | 537.9 | 33.1 | 28.6 | -498.1/448.8/918.5 |

**Illustrative arm paths.** Sampled at 1 ms. L free uses the worked example. L solo uses the D3L stripe and endpoints. R slide replays C10 azimuth on the game radius. R lever uses h −18° to +10° with 150 ms hold and sequential nominal phases for a geometric check. The lever test uses a linear hardware parameter between pose keys, without the small simulation overlap. The first lever solve reached 45° mismatch. Advancing the elbow plane during approach and changing the base lever swivel reduced that peak. Speeds below are model diagnostics.

| Path | ms | Max reach mm | Max mismatch ° | Min bend ° | Peak wrist m/s | Peak elbow m/s |
| --- | --- | --- | --- | --- | --- | --- |
| free_L | 295 | 501.2 | 37.2 | 50.9 | 2.8 | 3.09 |
| lever_R | 650 | 485.5 | 37.9 | 58 | 3.73 | 3.49 |
| solo_L | 300 | 537.8 | 32 | 28.6 | 0.95 | 0.87 |
| slide_R | 434 | 514.4 | 33.6 | 44.1 | 1.12 | 1.16 |

### Acceptance checks for integration

- Replay wet_01 and wet_02 without grip changes. Check glove-to-button distance from both cameras. The whole hand should not pulse on every correction.
- Replay C02, S02 and C13. Follow the visible thumb, rising elbow and glove-patch rotation. In a sole-support unwind, verify continuous L web contact and zero lift even if R changes direction or the lever request ends mid-feed.
- Replay C10 and C16 at their own durations. Hold L throughout. Verify a curved thumb opening, travel along the tube and a late wrap. A free transfer must clear the rear pads before moving over a spoke.
- Exercise a queued shift during reversal, a repeat pull, R lever priority, cancellation, full throw and a quick return to a moving wheel. Validate the same tick for blade, sound, gear, hydraulic pressure, shoe and pedal. Verify the downshift with L still supporting.
- Sweep all newly baked poses and intermediate blends against the rim, spokes, lever, blade, sleeves, opposite hand and cabin. Reject any interval without a support. Compare playback across frame rates and both cameras. Validate the rendered cuff, shadow and contact silhouette separately.

The reference frames, numerical tests and diagrams were reviewed offline. The proposed glove shapes have not been retargeted to a new mesh, swept on that mesh, run in Godot or accepted by the player. No 3D motion capture, pressure telemetry, anatomical joint tracking, calibrated click timing or independent speed factor was available.
