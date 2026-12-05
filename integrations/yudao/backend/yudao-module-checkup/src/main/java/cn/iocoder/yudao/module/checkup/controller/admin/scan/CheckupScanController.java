package cn.iocoder.yudao.module.checkup.controller.admin.scan;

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

@Tag(name = "管理后台 - 扫描与问题")
@RestController
@RequestMapping("/checkup/scan")
public class CheckupScanController {

    @Resource
    private CheckupServiceClient checkupServiceClient;

    @GetMapping("/catalog")
    @Operation(summary = "获得规则目录")
    @PreAuthorize("@ss.hasPermission('checkup:scan:query')")
    public CommonResult<JsonNode> getRuleCatalog() {
        return success(checkupServiceClient.getRuleCatalog());
    }

    @PostMapping("/run")
    @Operation(summary = "执行扫描")
    @PreAuthorize("@ss.hasPermission('checkup:scan:run')")
    public CommonResult<JsonNode> runScan(@RequestBody ObjectNode body) {
        String projectId = required(body, "project_id");
        ObjectNode payload = body.deepCopy();
        payload.remove("project_id");
        return success(checkupServiceClient.runScan(projectId, payload));
    }

    @GetMapping("/list")
    @Operation(summary = "获得扫描历史")
    @PreAuthorize("@ss.hasPermission('checkup:scan:query')")
    public CommonResult<JsonNode> getScanList(
            @RequestParam("projectId") String projectId,
            @RequestParam(value = "limit", defaultValue = "50") Integer limit,
            @RequestParam(value = "offset", defaultValue = "0") Integer offset) {
        return success(checkupServiceClient.listScans(projectId, limit, offset));
    }

    @GetMapping("/get")
    @Operation(summary = "获得扫描详情")
    @PreAuthorize("@ss.hasPermission('checkup:scan:query')")
    public CommonResult<JsonNode> getScan(
            @RequestParam("projectId") String projectId,
            @RequestParam("id") String id) {
        return success(checkupServiceClient.getScan(projectId, id));
    }

    @GetMapping("/runs")
    @Operation(summary = "获得规则执行状态")
    @PreAuthorize("@ss.hasPermission('checkup:scan:query')")
    public CommonResult<JsonNode> getScanRuns(
            @RequestParam("projectId") String projectId,
            @RequestParam("id") String id) {
        return success(checkupServiceClient.getScanRuns(projectId, id));
    }

    @PostMapping("/retry")
    @Operation(summary = "重试失败或部分完成的扫描")
    @PreAuthorize("@ss.hasPermission('checkup:scan:run')")
    public CommonResult<JsonNode> retryScan(@RequestBody ObjectNode body) {
        String projectId = required(body, "project_id");
        String id = required(body, "id");
        return success(checkupServiceClient.retryScan(projectId, id));
    }

    @GetMapping("/finding/list")
    @Operation(summary = "获得问题列表")
    @PreAuthorize("@ss.hasPermission('checkup:finding:query')")
    public CommonResult<JsonNode> getFindingList(
            @RequestParam("projectId") String projectId,
            @RequestParam(value = "scanId", required = false) String scanId,
            @RequestParam(value = "severity", required = false) String severity,
            @RequestParam(value = "status", required = false) String status,
            @RequestParam(value = "ruleId", required = false) String ruleId,
            @RequestParam(value = "system", required = false) String system,
            @RequestParam(value = "q", required = false) String q,
            @RequestParam(value = "limit", defaultValue = "100") Integer limit,
            @RequestParam(value = "offset", defaultValue = "0") Integer offset) {
        return success(checkupServiceClient.listFindings(
                projectId, scanId, severity, status, ruleId, system, q, limit, offset
        ));
    }

    @GetMapping("/finding/get")
    @Operation(summary = "获得问题详情")
    @PreAuthorize("@ss.hasPermission('checkup:finding:query')")
    public CommonResult<JsonNode> getFinding(
            @RequestParam("projectId") String projectId,
            @RequestParam("id") String id) {
        return success(checkupServiceClient.getFinding(projectId, id));
    }

    @PutMapping("/finding/update")
    @Operation(summary = "更新问题状态与责任人")
    @PreAuthorize("@ss.hasPermission('checkup:finding:manage')")
    public CommonResult<JsonNode> updateFinding(@RequestBody ObjectNode body) {
        String projectId = required(body, "project_id");
        String id = required(body, "id");
        ObjectNode payload = body.deepCopy();
        payload.remove("project_id");
        payload.remove("id");
        return success(checkupServiceClient.updateFinding(projectId, id, payload));
    }

    @GetMapping("/finding/events")
    @Operation(summary = "获得问题状态历史")
    @PreAuthorize("@ss.hasPermission('checkup:finding:query')")
    public CommonResult<JsonNode> getFindingEvents(
            @RequestParam("projectId") String projectId,
            @RequestParam("id") String id) {
        return success(checkupServiceClient.listFindingEvents(projectId, id));
    }

    private String required(ObjectNode body, String field) {
        String value = body.path(field).asText(null);
        if (!StringUtils.hasText(value)) {
            throw new ServiceException(400, "缺少参数：" + field);
        }
        return value;
    }
}
