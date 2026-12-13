
package com.motioncraft;

import org.bukkit.Bukkit;
import org.bukkit.FluidCollisionMode;
import org.bukkit.Location;
import org.bukkit.World;
import org.bukkit.command.Command;
import org.bukkit.command.CommandExecutor;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.entity.TNTPrimed;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitRunnable;
import org.bukkit.util.RayTraceResult;
import org.bukkit.util.Vector;

import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

public class TNTLauncher implements CommandExecutor {

    private final JavaPlugin plugin;
    private final Set<UUID> active = new HashSet<>();

    private static final double MAX_RANGE = 10.0;
    private static final double SPEED = 0.5;
    private static final float EXPLOSION_POWER = 2.0f;

    public TNTLauncher(JavaPlugin plugin) {
        this.plugin = plugin;
    }

    @Override
    public boolean onCommand(
            CommandSender sender,
            Command command,
            String label,
            String[] args) {

        Player player;

        if (sender instanceof Player p) {
            player = p;
        } else if (args.length >= 1) {
            player = Bukkit.getPlayerExact(args[0]);
        } else if (Bukkit.getOnlinePlayers().size() == 1) {
            player = Bukkit.getOnlinePlayers()
                    .iterator().next();
        } else {
            sender.sendMessage("Usage: tntlaunch <player>");
            return true;
        }

        if (player == null) {
            sender.sendMessage("Player not found.");
            return true;
        }

        launchTNT(player);
        return true;
    }

    private void launchTNT(Player player) {

        UUID playerId = player.getUniqueId();

        if (active.contains(playerId)) {
            player.sendMessage("TNT already flying.");
            return;
        }

        // 플레이어 발 위치에서 Y+2
        Location start = player.getLocation()
                .clone().add(0, 2, 0);

        // 생성 위치와 위쪽 공간 확인
        if (!start.getBlock().getType().isAir()
                || !start.clone().add(0, 0.5, 0)
                        .getBlock().getType().isAir()) {

            player.sendMessage(
                    "TNT_LAUNCH failed: space blocked."
            );
            return;
        }

        World world = player.getWorld();

        // 플레이어 시선 방향 (상하 각도 포함)
        Vector direction = player.getEyeLocation()
                .getDirection().normalize();

        TNTPrimed tnt = world.spawn(
                start, TNTPrimed.class
        );

        tnt.setFuseTicks(100);
        tnt.setGravity(false);
        tnt.setVelocity(new Vector(0, 0, 0));
        tnt.setSource(player);

        active.add(playerId);

        player.sendMessage(
                "MotionCraft: TNT_LAUNCH!"
        );

        plugin.getLogger().info(
                "TNT launched by " + player.getName()
        );

        new BukkitRunnable() {

            private Location current = start.clone();
            private double traveled = 0.0;

            @Override
            public void run() {

                if (!tnt.isValid() || !player.isOnline()) {
                    if (tnt.isValid()) {
                        tnt.remove();
                    }
                    active.remove(playerId);
                    cancel();
                    return;
                }

                double step = Math.min(
                        SPEED, MAX_RANGE - traveled
                );

                if (step <= 0) {
                    explode(current);
                    return;
                }

                // 현재 위치에서 다음 이동 구간의 벽 검사
                RayTraceResult hit = world.rayTraceBlocks(
                        current,
                        direction,
                        step,
                        FluidCollisionMode.NEVER,
                        true
                );

                if (hit != null) {

                    Vector hitPos = hit.getHitPosition();

                    Location impact = new Location(
                            world,
                            hitPos.getX(),
                            hitPos.getY(),
                            hitPos.getZ()
                    );

                    impact.subtract(
                            direction.clone().multiply(0.15)
                    );

                    plugin.getLogger().info(
                            "TNT hit a wall."
                    );

                    explode(impact);
                    return;
                }

                // TNT를 시선 방향으로 이동
                current.add(
                        direction.clone().multiply(step)
                );

                tnt.teleport(current);
                traveled += step;

                // 최대 10블록 도달
                if (traveled >= MAX_RANGE - 0.001) {
                    plugin.getLogger().info(
                            "TNT reached 10 blocks."
                    );

                    explode(current);
                }
            }

            private void explode(Location location) {

                if (tnt.isValid()) {
                    tnt.remove();
                }

                active.remove(playerId);

                // 실제 폭발, 지형 파괴 및 불 생성 없음
                world.createExplosion(
                        location,
                        EXPLOSION_POWER,
                        false,
                        false
                );

                player.sendMessage(
                        "MotionCraft: TNT exploded!"
                );

                cancel();
            }

        }.runTaskTimer(plugin, 1L, 1L);
    }
}


