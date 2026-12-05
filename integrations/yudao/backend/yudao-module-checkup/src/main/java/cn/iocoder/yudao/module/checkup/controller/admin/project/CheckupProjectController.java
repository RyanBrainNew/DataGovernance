package cn.iocoder.yudao.module.checkup.controller.admin.project;

import cn.iocoder.yudao.framework.common.pojo.CommonResult;
import cn.iocoder.yudao.framework.common.exception.ServiceException;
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

@Tag(name = "管理后台 - 数据治理体检项目")
@RestController
@RequestMapping("/checkup/project")
public class CheckupProjectController {

    @Resource
    private CheckupServiceClient checkupServiceClient;

    @GetMapping("/meta")
    @Operation(summary = "获得体检平台目录与范围阈值")
    @PreAuthorize("@ss.hasPermission('checkup:project:query')")
    public CommonResult<JsonNode> getMeta() {
        return success(checkupServiceClient.getMeta());
    }

    @GetMapping("/list")
    @Operation(summary = "获得体检项目分页")
    @PreAuthorize("@ss.hasPermission('checkup:project:query')")
    public CommonResult<JsonNode> getProjectList(
            @RequestParam(value = "q", required = false) String q,
            @RequestParam(value = "status", required = false) String status,
            @RequestParam(value = "limit", defaultValue = "50") Integer limit,
            @RequestParam(value = "offset", defaultValue = "0") Integer offset) {
        return success(checkupServiceClient.listProjects(q, status, limit, offset));
    }

    @GetMapping("/get")
    @Operation(summary = "获得体检项目详情")
    @PreAuthorize("@ss.hasPermission('checkup:project:query')")
    public CommonResult<JsonNode> getProject(@RequestParam("id") String id) {
        return success(checkupServiceClient.getProject(id));
    }

    @GetMapping("/audit")
    @Operation(summary = "获得体检项目审计日志")
    @PreAuthorize("@ss.hasPermission('checkup:project:query')")
    public CommonResult<JsonNode> getProjectAudit(@RequestParam("id") String id) {
        return success(checkupServiceClient.getProjectAudit(id));
    }

    @PostMapping("/create")
    @Operation(summary = "创建体检项目")
    @PreAuthorize("@ss.hasPermission('checkup:project:create')")
    public CommonResult<JsonNode> createProject(@RequestBody ObjectNode body) {
        return success(checkupServiceClient.createProject(body));
    }

    @PutMapping("/update")
    @Operation(summary = "修改体检项目")
    @PreAuthorize("@ss.hasPermission('checkup:project:update')")
    public CommonResult<JsonNode> updateProject(@RequestBody ObjectNode body) {
        String id = body.path("id").asText(null);
        if (!StringUtils.hasText(id)) {
            throw new ServiceException(400, "缺少项目编号");
        }
        ObjectNode payload = body.deepCopy();
        payload.remove("id");
        return success(checkupServiceClient.updateProject(id, payload));
    }

    @PostMapping("/activate")
    @Operation(summary = "启动体检项目并冻结范围")
    @PreAuthorize("@ss.hasPermission('checkup:project:manage')")
    public CommonResult<JsonNode> activateProject(@RequestBody ObjectNode body) {
        String id = body.path("id").asText(null);
        if (!StringUtils.hasText(id)) {
            throw new ServiceException(400, "缺少项目编号");
        }
        boolean acknowledgeWarnings = body.path("acknowledge_warnings").asBoolean(false);
        return success(checkupServiceClient.activateProject(id, acknowledgeWarnings));
    }

    @PostMapping("/archive")
    @Operation(summary = "归档体检项目")
    @PreAuthorize("@ss.hasPermission('checkup:project:manage')")
    public CommonResult<JsonNode> archiveProject(@RequestBody ObjectNode body) {
        String id = body.path("id").asText(null);
        if (!StringUtils.hasText(id)) {
            throw new ServiceException(400, "缺少项目编号");
        }
        return success(checkupServiceClient.archiveProject(id));
    }
}
