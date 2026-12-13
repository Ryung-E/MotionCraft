
package com.motioncraft;

import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.Particle;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.ItemDisplay;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.BlockIgniteEvent;
import org.bukkit.event.block.BlockBurnEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitRunnable;
import org.bukkit.util.Vector;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

public class FireRingPlugin
        extends JavaPlugin implements Listener {

    private static final int RADIUS = 4;
    private static final int TRAVEL_TICKS = 12;
    private static final int FIRE_TICKS = 60;

    private final Set<Block> flames = new HashSet<>();
    private final List<ItemDisplay> displays = new ArrayList<>();

    private boolean active = false;

    @Override
    public void onEnable() {
        Bukkit.getPluginManager().registerEvents(this, this);
        getCommand("firering").setExecutor(this);
        getLogger().info("MotionCraftFire enabled");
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
            player = Bukkit.getOnlinePlayers().iterator().next();
        } else {
            sender.sendMessage("Usage: firering <player>");
            return true;
        }

        if (player == null) {
            sender.sendMessage("Player not found.");
            return true;
        }

        castFireRing(player);
        return true;
    }

    private void castFireRing(Player player) {

        if (active) {
            player.sendMessage("FIRE_RING already active.");
            return;
        }

        World world = player.getWorld();
        Location playerPos = player.getLocation();

        int cx = playerPos.getBlockX();
        int cy = playerPos.getBlockY();
        int cz = playerPos.getBlockZ();

        // 플레이어 Y + 2 위치에서 생성
        Location start = new Location(
                world,
                cx + 0.5,
                cy + 2.2,
                cz + 0.5
        );

        // 시작 위치가 막혀 있다면 실패
        if (!start.getBlock().getType().isAir()) {
            player.sendMessage(
                    "FIRE_RING failed: space blocked."
            );
            return;
        }

        // 기존 화염진과 같은 반지름 4블록
        List<Block> targets = new ArrayList<>();

        for (int dx = -RADIUS; dx <= RADIUS; dx++) {
            for (int dz = -RADIUS; dz <= RADIUS; dz++) {

                double distance = Math.hypot(dx, dz);

                if (distance < RADIUS - 0.5
                        || distance >= RADIUS + 0.5) {
                    continue;
                }

                Block block = world.getBlockAt(
                        cx + dx, cy, cz + dz
                );

                // 기존 블록 보호 및 바닥 확인
                if (block.getType().isAir()
                        && block.getRelative(
                                BlockFace.DOWN
                        ).getType().isSolid()) {
                    targets.add(block);
                }
            }
        }

        if (targets.isEmpty()) {
            player.sendMessage(
                    "FIRE_RING failed: no valid targets."
            );
            return;
        }

        active = true;

        // FIRE_CHARGE 아이템 표시 엔티티 생성
        for (Block target : targets) {
            ItemDisplay display = world.spawn(
                    start, ItemDisplay.class
            );

            display.setItemStack(
                    new ItemStack(Material.FIRE_CHARGE)
            );
            display.setItemDisplayTransform(
                    ItemDisplay.ItemDisplayTransform.FIXED
            );
            display.setPersistent(false);

            displays.add(display);
        }

        player.sendMessage(
                "MotionCraft: FIRE_RING launched!"
        );

        new BukkitRunnable() {

            private int tick = 0;

            @Override
            public void run() {
                tick++;

                double progress = Math.min(
                        1.0,
                        (double) tick / TRAVEL_TICKS
                );

                // 중앙에서 원형 목표 지점으로 이동
                for (int i = 0; i < displays.size(); i++) {
                    ItemDisplay display = displays.get(i);
                    Block target = targets.get(i);

                    Location end = target.getLocation()
                            .add(0.5, 0.5, 0.5);

                    Vector movement = end.toVector()
                            .subtract(start.toVector())
                            .multiply(progress);

                    Location current = start.clone()
                            .add(movement);

                    if (display.isValid()) {
                        display.teleport(current);

                        world.spawnParticle(
                                Particle.FLAME,
                                current,
                                3, 0.08, 0.08, 0.08, 0.0
                        );
                    }
                }

                if (tick < TRAVEL_TICKS) {
                    return;
                }

                // 화염구 엔티티 제거
                for (ItemDisplay display : displays) {
                    if (display.isValid()) {
                        display.remove();
                    }
                }
                displays.clear();

                // 원형 목표 위치에서 폭발
                for (int i = 0; i < targets.size(); i++) {

                    Block block = targets.get(i);
                    Location impact = block.getLocation()
                            .add(0.5, 0.5, 0.5);

                    world.spawnParticle(
                            Particle.EXPLOSION,
                            impact,
                            1
                    );

                    // 일부 지점에 비파괴 폭발
                    if (i % 3 == 0) {
                        world.createExplosion(
                                impact,
                                0.7f,
                                false,
                                false
                        );
                    }
                }

                // 실제 화염 생성
                for (Block block : targets) {
                    if (block.getType().isAir()) {
                        block.setType(Material.FIRE, false);
                        flames.add(block);
                    }
                }

                player.sendMessage(
                        "MotionCraft: FIRE_RING ignited!"
                );

                // 3초 후 생성한 화염 제거
                Bukkit.getScheduler().runTaskLater(
                        FireRingPlugin.this,
                        FireRingPlugin.this::cleanup,
                        FIRE_TICKS
                );

                cancel();
            }
        }.runTaskTimer(this, 1L, 1L);
    }

    // 마법 화염의 주변 확산 차단
    @EventHandler
    public void onIgnite(BlockIgniteEvent event) {
        if (event.getCause()
                == BlockIgniteEvent.IgniteCause.SPREAD
                && flames.contains(event.getIgnitingBlock())) {
            event.setCancelled(true);
        }
    }

    // 마법 화염으로 인한 주변 블록 연소 방지
    @EventHandler
    public void onBurn(BlockBurnEvent event) {
        if (flames.contains(event.getIgnitingBlock())) {
            event.setCancelled(true);
        }
    }

    private void cleanup() {

        for (ItemDisplay display : displays) {
            if (display.isValid()) {
                display.remove();
            }
        }
        displays.clear();

        for (Block block : flames) {
            if (block.getType() == Material.FIRE) {
                block.setType(Material.AIR, false);
            }
        }
        flames.clear();

        active = false;
        getLogger().info("FIRE_RING cleanup completed");
    }

    @Override
    public void onDisable() {
        cleanup();
    }
}

