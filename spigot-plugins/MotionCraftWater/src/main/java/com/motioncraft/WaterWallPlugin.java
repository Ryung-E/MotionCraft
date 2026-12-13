
package com.motioncraft;

import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.Location;
import org.bukkit.block.Block;
import org.bukkit.block.data.BlockData;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.block.BlockFromToEvent;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.util.Vector;

import java.util.HashMap;
import java.util.Map;

public class WaterWallPlugin
        extends JavaPlugin implements Listener {

    private final Map<Block, BlockData> saved =
            new HashMap<>();

    private boolean active = false;

    @Override
    public void onEnable() {
        Bukkit.getPluginManager()
                .registerEvents(this, this);

        getCommand("waterwall").setExecutor(this);
	getCommand("tntlaunch").setExecutor(		
		new TNTLauncher(this)
	);
        getLogger().info(
                "MotionCraft WaterWall enabled"
        );
    }

    // =====================================
    // 플레이어 및 콘솔 명령 처리
    // =====================================

    @Override
    public boolean onCommand(
            CommandSender sender,
            Command command,
            String label,
            String[] args) {

        Player player;

        if (sender instanceof Player p) {
            player = p;
        }
        else if (args.length >= 1) {
            player = Bukkit.getPlayerExact(args[0]);
        }
        else if (Bukkit.getOnlinePlayers().size() == 1) {
            player = Bukkit.getOnlinePlayers()
                    .iterator().next();
        }
        else {
            sender.sendMessage(
                    "Usage: waterwall <player>"
            );
            return true;
        }

        if (player == null) {
            sender.sendMessage("Player not found.");
            return true;
        }

        castWaterWall(player);

        sender.sendMessage(
                "WATER_WALL requested for "
                + player.getName()
        );

        return true;
    }

    // =====================================
    // 물의 방벽 생성
    // =====================================

    private void castWaterWall(Player player) {

        if (active) {
            player.sendMessage(
                    "Water wall is already active."
            );
            return;
        }

        Location origin = player.getLocation();

        Vector forward = origin.getDirection();
        forward.setY(0);

        if (forward.lengthSquared() < 0.0001) {
            return;
        }

        forward.normalize();

        Vector side = new Vector(
                -forward.getZ(), 0, forward.getX()
        );

        Location center = origin.clone().add(
                forward.clone().multiply(4)
        );

        int baseY = origin.getBlockY();

        for (int offset = -2; offset <= 2; offset++) {
            for (int height = 0; height < 3; height++) {

                int x = (int) Math.round(
                        center.getX()
                        + side.getX() * offset
                );

                int z = (int) Math.round(
                        center.getZ()
                        + side.getZ() * offset
                );

                Block block = origin.getWorld()
                        .getBlockAt(x, baseY + height, z);

                if (!block.getType().isAir()) {
                    continue;
                }

                saved.putIfAbsent(
                        block,
                        block.getBlockData().clone()
                );
            }
        }

        if (saved.isEmpty()) {
            player.sendMessage(
                    "Water wall: no available space."
            );
            return;
        }

        active = true;

        for (Block block : saved.keySet()) {
            block.setType(Material.WATER, false);
        }

        player.sendMessage(
                "MotionCraft: WATER_WALL!"
        );

        getLogger().info(
                "WATER_WALL created: "
                + saved.size() + " blocks"
        );

        // 60 ticks = 약 3초
        Bukkit.getScheduler().runTaskLater(
                this,
                this::restoreWaterWall,
                60L
        );
    }

    // =====================================
    // 물의 외부 흐름 차단
    // =====================================

    @EventHandler
    public void onWaterFlow(BlockFromToEvent event) {
        if (active && saved.containsKey(event.getBlock())) {
            event.setCancelled(true);
        }
    }

    // =====================================
    // 원래 상태 복원
    // =====================================

    private void restoreWaterWall() {

        if (!active) {
            return;
        }

        for (Map.Entry<Block, BlockData> entry
                : saved.entrySet()) {

            Block block = entry.getKey();

            if (block.getType() == Material.WATER) {
                block.setBlockData(
                        entry.getValue(), false
                );
            }
        }

        saved.clear();
        active = false;

        getLogger().info(
                "WATER_WALL restored"
        );
    }

    @Override
    public void onDisable() {
        restoreWaterWall();
    }
}

