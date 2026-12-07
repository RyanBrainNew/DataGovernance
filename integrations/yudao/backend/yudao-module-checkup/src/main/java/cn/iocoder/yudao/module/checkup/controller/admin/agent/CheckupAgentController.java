package cn.iocoder.yudao.module.checkup.controller.admin.agent;

import cn.iocoder.yudao.framework.common.exception.ServiceException;
import cn.iocoder.yudao.framework.common.pojo.CommonResult;
import cn.iocoder.yudao.module.checkup.service.CheckupServiceClient;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.node.ObjectNode;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.annotation.Resource;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.util.StringUtils;
import org.springframework.web.bind.annotation.*;

import static cn.iocoder.yudao.framework.common.pojo.CommonResult.success;

@Tag(name = "管理后台 - AI 接入工作区")
@RestController
@RequestMapping("/checkup/agent")
public class CheckupAgentController {

    @Resource
    private CheckupServiceClient checkupServiceClient;

    @GetMapping("/examples")
    @Operation(summary = "获得 AI 接入示例路径")
    @PreAuthorize("@ss.hasPermission('checkup:agent:query')")
    public CommonResult<JsonNode> getExamples() {
        return success(checkupServiceClient.getAgentExamples());
    }

    @GetMapping("/mcp-status")
    @Operation(summary = "获得 MCP 服务注册与连通性")
    @PreAuthorize("@ss.hasPermission('checkup:agent:query')")
    public CommonResult<JsonNode> getMcpStatus() {
        return success(checkupServiceClient.getAgentMcpStatus());
    }

    @GetMapping("/project-status")
    @Operation(summary = "获得项目的 AI 会话与待确认状态")
    @PreAuthorize("@ss.hasPermission('checkup:agent:query')")
    public CommonResult<JsonNode> getProjectStatus(@RequestParam("projectId") String projectId) {
        return success(checkupServiceClient.getAgentProjectStatus(projectId));
    }

    @PostMapping("/session")
    @Operation(summary = "创建 AI 接入会话")
    @PreAuthorize("@ss.hasPermission('checkup:agent:query')")
    public CommonResult<JsonNode> createSession(@RequestBody ObjectNode body) {
        return success(checkupServiceClient.createAgentSession(required(body, "projectId")));
    }

    @PostMapping("/message")
    @Operation(summary = "发送 AI 接入消息")
    @PreAuthorize("@ss.hasPermission('checkup:agent:query')")
    public CommonResult<JsonNode> sendMessage(@RequestBody ObjectNode body) {
        return success(checkupServiceClient.sendAgentMessage(
                required(body, "sessionId"),
                required(body, "message")
        ));
    }

    @PostMapping("/confirm")
    @Operation(summary = "人工确认 AI 建议并执行")
    @PreAuthorize("@ss.hasPermission('checkup:agent:confirm')")
    public CommonResult<JsonNode> confirm(@RequestBody ObjectNode body) {
        return success(checkupServiceClient.confirmAgent(required(body, "confirmationId")));
    }

    @GetMapping("/trace")
    @Operation(summary = "获得 AI 工具轨迹")
    @PreAuthorize("@ss.hasPermission('checkup:agent:query')")
    public CommonResult<JsonNode> getTrace(
            @RequestParam("projectId") String projectId,
            @RequestParam(value = "limit", defaultValue = "50") Integer limit) {
        return success(checkupServiceClient.getAgentTrace(projectId, limit));
    }

    private String required(ObjectNode body, String field) {
        String value = body.path(field).asText(null);
        if (!StringUtils.hasText(value)) {
            throw new ServiceException(400, "缺少参数：" + field);
        }
        return value;
    }
}
